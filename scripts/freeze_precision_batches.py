"""Freeze matched Mini batches with the native CPU loader and eight-rank packing."""
import argparse
import json
import os
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dataset_new import V1Dataset, V1DatasetConfig
from models.common import IGNORE_LABEL_ID
from multipack_sampler import MultipackDistributedBatchSampler
from scripts.sample_continuation_epoch import digest, identity


def freeze(dataset, output, *, steps=100, world_size=8, local_tokens=32768):
    dataset, output = Path(dataset).resolve(), Path(output).absolute()
    if steps < 1 or world_size < 1 or local_tokens < 1:
        raise ValueError('Invalid replay dimensions')
    if output.exists():
        raise FileExistsError(output)
    epoch = dataset / 'epoch_3'
    receipt = json.loads((epoch / 'sampling-receipt.json').read_text())
    for name, expected in receipt['output_sha256'].items():
        if digest(epoch / name) != expected:
            raise ValueError(f'Sampled artifact hash mismatch: {name}')
    paths = list(epoch.glob('*.npy')) + [dataset / 'tokens.npy', dataset / 'metadata.json']
    before = {str(p): identity(p) for p in paths}
    loader = V1Dataset(V1DatasetConfig(seed=0, dataset_path=str(dataset),
        batch_max_length=local_tokens, drop_last_batch=True, target_only=True,
        rank=0, num_replicas=world_size))
    loader.set_epoch(3)
    loader._load_dataset_before_epoch_begin()
    lengths = loader._sampler.lengths
    samplers = [iter(MultipackDistributedBatchSampler(local_tokens, lengths,
        num_replicas=world_size, rank=rank, drop_last_batch=True).iter_with_info())
        for rank in range(world_size)]
    source_rows = np.load(epoch / 'source_rows.npy', mmap_mode='r', allow_pickle=False)
    planned = [[next(sampler) for sampler in samplers] for _ in range(steps)]
    # Warm only referenced token pages. os.pread releases the GIL while waiting
    # on shared-storage I/O; serial tiny mmap faults otherwise dominate replay.
    last_row = planned[-1][0][1]['global_row_end']
    token_ranges = set()
    for prefix in ('inst', 'resp'):
        starts = getattr(loader._data_indices, prefix + '_start')[:last_row]
        sizes = getattr(loader._data_indices, prefix + '_len')[:last_row]
        for start, size in zip(starts, sizes):
            lo = int(loader._data.offset) + int(start) * loader._data.dtype.itemsize
            hi = lo + int(size) * loader._data.dtype.itemsize
            token_ranges.add((lo, hi - lo))
    fd = os.open(dataset / 'tokens.npy', os.O_RDONLY)
    merged = []
    for start, size in sorted(token_ranges):
        end = start + size
        if merged and start <= merged[-1][1] + 4096 and end - merged[-1][0] <= 65536:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    def warm(span):
        start, size = span
        if len(os.pread(fd, size, start)) != size:
            raise IOError('Truncated token backing during prefetch')
    try:
        print(f'Prefetching {len(merged)} merged token spans with 128 CPU readers', flush=True)
        with ThreadPoolExecutor(max_workers=128) as pool:
            pending = [pool.submit(warm, (start, end - start)) for start, end in merged]
            for completed, future in enumerate(as_completed(pending), 1):
                future.result()
                if completed % 2000 == 0:
                    print(f'Prefetched {completed}/{len(merged)} token spans', flush=True)
    finally:
        os.close(fd)
    stage = output.with_name(output.name + '.building')
    stage.mkdir(parents=True)
    records = []
    for step in range(1, steps + 1):
        selections = planned[step - 1]
        common = selections[0][1]
        if any(info != common for _, info in selections):
            raise ValueError('Ranks disagree on global batch')
        rows = np.concatenate([indices for indices, _ in selections])
        if not np.array_equal(np.sort(rows), np.arange(common['global_row_start'], common['global_row_end'])):
            raise ValueError('Distributed batch is not a disjoint complete partition')
        for rank, (indices, info) in enumerate(selections):
            batch, scalars = loader._load_batch(indices)
            arrays = {name: tensor.numpy() for name, tensor in batch.items()}
            arrays.update(epoch_rows=indices, source_rows=source_rows[indices])
            name = f'step_{step:03d}_rank_{rank}.npz'
            np.savez(stage / name, **arrays)
            with np.load(stage / name, allow_pickle=False) as saved:
                if set(saved.files) != set(arrays) or any(not np.array_equal(saved[k], v) for k, v in arrays.items()):
                    raise ValueError('Batch serialization changed data')
            records.append(dict(step=step, rank=rank, file=name, sha256=digest(stage / name),
                supervised_tokens=int(np.count_nonzero(arrays['labels'] != IGNORE_LABEL_ID)),
                scalars={k: int(v) for k, v in scalars.items()}, resume_info=info))
        if step % 10 == 0:
            print(f'Frozen and verified {step}/{steps} optimizer batches across {world_size} ranks', flush=True)
    if before != {str(p): identity(p) for p in paths}:
        raise RuntimeError('Dataset changed during batch freezing')
    root = Path(__file__).resolve().parents[1]
    result = dict(schema_version=1, dataset=str(dataset), epoch_index=3, steps=steps,
        world_size=world_size, local_batch_tokens=local_tokens,
        global_batch_tokens=local_tokens*world_size, gradient_accumulation_steps=1,
        target_only=True, packing='native MultipackDistributedBatchSampler',
        sampling_receipt_sha256=digest(epoch / 'sampling-receipt.json'),
        implementation_sha256={name: digest(root / name) for name in
            ['dataset_new.py', 'multipack_sampler.py', 'models/flash_attention_prefixlm_v2.py',
             'scripts/freeze_precision_batches.py']},
        token_bank_identity=before[str(dataset / 'tokens.npy')],
        records=records)
    (stage / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    for path in stage.iterdir():
        with path.open('rb') as handle:
            os.fsync(handle.fileno())
    if output.exists():
        raise FileExistsError(output)
    stage.rename(output)
    print(f'Published frozen batches: {output}', flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    freeze(args.dataset, args.output)
