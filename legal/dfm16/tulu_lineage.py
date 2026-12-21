"""Reconcile Tulu v2 source labels with all assistant-prefix targets in each physical shard."""
import json
from itertools import groupby
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import BACK, DATA, HERE, ROOT, label, load, require, sha


def read_rows(raw):
    if raw.suffix=='.jsonl':
        with raw.open('rb') as f:
            yield from map(orjson.loads,f)
    else:
        for batch in pq.ParquetFile(raw).iter_batches(columns=['dataset','messages'],batch_size=1024):
            yield from batch.to_pylist()


def main():
    report = {}
    for folder in ('allenai_tulu_v2_sft_mixture','allenai_tulu_v2_sft_long_mixture'):
        base = DATA/'downloads/datasets'/folder
        for raw in sorted(p for p in base.rglob('*') if p.suffix in ('.jsonl','.parquet') and '.cache' not in p.parts):
            task = folder+'__'+'__'.join(raw.relative_to(base).parts)
            d = DATA/'tokenized_dfm11'/task
            starts = np.load(d/'inst_start.npy',mmap_mode='r')
            stops = np.load(d/'resp_start.npy',mmap_mode='r')+np.load(d/'resp_len.npy',mmap_mode='r')
            require(len(starts) and starts[0]==0 and np.array_equal(starts[1:],stops[:-1]),'noncontiguous native index')
            runs = []
            n = 0
            for name,rows in groupby(read_rows(raw),lambda r:r['dataset']):
                count = 0
                for r in rows:
                    for m in r['messages']:
                        require(not m.get('tool_calls') and isinstance(m.get('content'),str),'unexpected schema')
                    count += sum(i>0 and m['role'].lower()=='assistant' and bool(m['content'].strip())
                                 for i,m in enumerate(r['messages']))
                if count:
                    runs.append([name,n,n+count])
                    n += count
            # The frozen adapter visits these candidates in order, at most once.
            # Equality proves no candidate was skipped by subsequent token-level checks.
            require(n==len(starts), f'{task}: {n} eligible assistant turns vs {len(starts)} stored targets')
            report[task] = dict(source=label(raw),sha256=sha(raw),rows=n,runs=[
                [name,lo,hi,int(starts[lo]),int(stops[hi-1])] for name,lo,hi in runs])
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],shards=report),separators=(',',':')))


if __name__=='__main__':
    main()
