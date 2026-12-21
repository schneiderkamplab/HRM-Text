"""Sample a new ordered epoch from a finalized occurrence pool, without replacement.

Preserves complete row tuples and their multiplicities, including prior repairs.
This is an explicit continuation recipe, not a reconstruction of an upstream
sampler's missing RNG state. Publishes an isolated dataset view atomically.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil

import numpy as np

FIELDS = ('inst_start', 'inst_len', 'resp_start', 'resp_len')


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def identity(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def sample(base, output, *, source_epoch=2, target_epoch=3, seed=15003,
           chunk_rows=1_000_000):
    base, output = Path(base).resolve(), Path(output).absolute()
    if source_epoch < 0 or target_epoch <= source_epoch or chunk_rows < 1:
        raise ValueError('Invalid epoch or chunk size')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if base == output or base in output.parents:
        raise ValueError('Output must be outside the original dataset')
    metadata = json.loads((base / 'metadata.json').read_text())
    verified = json.loads((base / 'full-mixture-verified.json').read_text())
    expected = next(e for e in verified['epochs'] if e['epoch'] == source_epoch)
    folder = base / f'epoch_{source_epoch}'
    source_paths = [folder / (f + '.npy') for f in FIELDS]
    source_paths += [base / 'metadata.json', base / 'full-mixture-verified.json']
    if (folder / 'category_id.npy').exists():
        source_paths.append(folder / 'category_id.npy')
    before = {str(p): identity(p) for p in source_paths + [base / 'tokens.npy']}
    source_hashes = {str(p): digest(p) for p in source_paths}
    arrays = {f: np.load(folder / (f + '.npy'), mmap_mode='r', allow_pickle=False) for f in FIELDS}
    count = expected['rows']
    if any(a.ndim != 1 or len(a) != count or a.dtype.kind not in 'iu' for a in arrays.values()):
        raise ValueError('Source index shape/type mismatch')
    tokens = np.load(base / 'tokens.npy', mmap_mode='r', allow_pickle=False)
    stored = len(tokens)
    if stored != verified['stored_tokens']:
        raise ValueError('Token store size mismatch')
    total = 0
    for start in range(0, count, chunk_rows):
        x = {k: a[start:start + chunk_rows] for k, a in arrays.items()}
        for prefix in ('inst', 'resp'):
            pos, length = x[prefix + '_start'], x[prefix + '_len']
            if np.any(pos < 0) or np.any(pos > stored) or np.any(length < 1) or np.any(length > stored - pos):
                raise ValueError('Invalid source row bounds or empty sequence')
        if np.any(x['inst_len'] > metadata['max_seq_len']) or np.any(x['resp_len'] > metadata['max_seq_len'] - x['inst_len']):
            raise ValueError('Source row exceeds context')
        total += int(x['inst_len'].sum(dtype=np.uint64)) + int(x['resp_len'].sum(dtype=np.uint64))
    if total != expected['tokens']:
        raise ValueError('Source token count differs from verified receipt')
    output.parent.mkdir(parents=True, exist_ok=True)
    required = count * (8 + sum(a.dtype.itemsize for a in arrays.values())) * 1.1
    if shutil.disk_usage(output.parent).free < required:
        raise OSError('Insufficient disk space')
    stage = output.with_name(output.name + '.building')
    stage.mkdir()  # Fail closed on an existing/incomplete invocation.
    dest = stage / f'epoch_{target_epoch}'
    dest.mkdir()
    print(f'Validated {count} source occurrences; sampling PCG64 seed={seed}', flush=True)
    rng = np.random.Generator(np.random.PCG64(seed))
    order = rng.permutation(count)
    np.save(dest / 'source_rows.npy', order, allow_pickle=False)
    fields = list(FIELDS)
    if (folder / 'category_id.npy').exists():
        fields.append('category_id')
    for field in fields:
        src = np.load(folder / (field + '.npy'), allow_pickle=False)
        if src.ndim != 1 or len(src) != count:
            raise ValueError('Sidecar shape mismatch')
        arr = np.lib.format.open_memmap(dest / (field + '.npy'), mode='w+', dtype=src.dtype, shape=(count,))
        for start in range(0, count, chunk_rows):
            stop = min(count, start + chunk_rows)
            arr[start:stop] = src[order[start:stop]]
        arr.flush()
        del arr
        # Verify persisted tuples against the recorded source-row mapping.
        arr = np.load(dest / (field + '.npy'), mmap_mode='r', allow_pickle=False)
        for start in range(0, count, chunk_rows):
            stop = min(count, start + chunk_rows)
            if not np.array_equal(arr[start:stop], src[order[start:stop]]):
                raise ValueError('Persisted row mapping mismatch')
        del arr, src
        print(f'Written and verified {field}', flush=True)
    after = {str(p): identity(p) for p in source_paths + [base / 'tokens.npy']}
    if before != after:
        raise RuntimeError('Source mutated during sampling')
    for entry in base.iterdir():
        if entry.name.startswith('epoch_') and entry.is_dir() and entry.name != dest.name:
            (stage / entry.name).symlink_to(entry)
    (stage / 'tokens.npy').symlink_to(base / 'tokens.npy')
    for name in ('metadata.json', 'chat_template.jinja'):
        if (base / name).exists():
            shutil.copy2(base / name, stage / name)
    receipt = dict(schema_version=1, policy='uniform_permutation_of_finalized_occurrences_without_replacement',
                   source_epoch=source_epoch, target_epoch=target_epoch, seed=seed,
                   bit_generator='PCG64', numpy_version=np.__version__, rows=count, tokens=total,
                   autoregressive_tokens=total-count, stored_tokens=stored, source_root=str(base),
                   source_sha256=source_hashes, source_identity=before,
                   output_sha256={p.name: digest(p) for p in dest.glob('*.npy')},
                   script_sha256=digest(Path(__file__)),
                   category_coverage='inherited' if 'category_id' in fields else 'unavailable',
                   validation='all rows checked for bounds, context, totals and persisted source mapping',
                   original_epochs_unchanged=True,
                   limitations=['Token backing shared read-only by convention; full token-bank hash not recomputed.',
                                'Preserves finalized occurrence multiplicities; does not draw new examples from upstream reservoirs.'])
    (dest / 'sampling-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    for path in dest.iterdir():
        with path.open('rb') as handle:
            os.fsync(handle.fileno())
    # Output must remain absent; no replacement of an existing campaign.
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    stage.rename(output)
    print(f'Published {output}', flush=True)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=15003)
    args = parser.parse_args()
    sample(args.base, args.output, seed=args.seed)
