"""Measure exact intersections between PubMedQA test examples and frozen epoch indices."""
import gzip
import json
from pathlib import Path

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha


def main():
    receipt = HERE/'pubmedqa-benchmark.json'
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'dfm16_qiaojin_pubmedqa/tokenized' in line:
                row = orjson.loads(line)
                name = Path(row['locator']).name
                require(bases.setdefault(name,row['shard_start']) == row['shard_start'], 'ambiguous shard base')
    ranges = sorted((bases[r['shard']]+r['start'], bases[r['shard']]+r['end'])
                    for r in load(receipt)['ranges'])
    low, high = np.array(ranges, dtype=np.int64).T
    require(np.all(low[1:]>=high[:-1]), 'overlapping test examples')
    epochs = []
    for summary in load(BACK/'validated.json')['epochs']:
        folder = BACK/f"epoch_{summary['epoch']}"
        arrays = [np.load(folder/(k+'.npy'),mmap_mode='r')
                  for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==summary['rows'] for a in arrays), 'epoch index size mismatch')
        occurrences = tokens = 0
        distinct = set()
        for i in range(0,summary['rows'],1_000_000):
            covered = np.zeros(len(arrays[0][i:i+1_000_000]),dtype=bool)
            for starts,lens in zip(arrays[::2],arrays[1::2]):
                start = starts[i:i+1_000_000].astype(np.int64)
                end = start+lens[i:i+1_000_000]
                selected = np.flatnonzero((start<high[-1]) & (end>low[0]) & (end>start))
                j = np.searchsorted(high,start[selected],side='right')
                hit = end[selected]>low[j]
                positions, idx = selected[hit], j[hit]
                require(np.all(start[positions]>=low[idx]) and np.all(end[positions]<=high[idx]),'partial cross-example intersection')
                tokens += int((end[positions]-start[positions]).sum())
                covered[positions] = True
                distinct.update(idx.tolist())
            occurrences += int(covered.sum())
        epochs.append(dict(epoch=summary['epoch'], matching_epoch_rows=occurrences,
                           distinct_test_examples=len(distinct), indexed_tokens=tokens))
    print(json.dumps(dict(test_receipt_sha256=sha(receipt), validated_sha256=sha(BACK/'validated.json'),
                          backing=load(HERE/'backing.json')['digest'],epochs=epochs),indent=2))


if __name__ == '__main__':
    main()
