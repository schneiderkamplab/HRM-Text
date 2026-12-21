"""Reconcile each converted UltraData input with the original and selected target indices."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path

import numpy as np
import orjson

from build import HERE, load, require, sha


def read_indices(folder):
    return [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]


def check(shard):
    original = Path(shard['original'])
    selected = Path(shard['directory'])
    a,b,c,d = read_indices(original)
    x,y,z,w = read_indices(selected)
    require(np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'original boundaries')
    take = a.searchsorted(x)
    require(np.all(take<len(a)) and np.all(take[1:]>take[:-1]),'invalid selected indices')
    require(all(np.array_equal(first[take],second) for first,second in zip((a,b,c,d),(x,y,z,w))),'selected boundaries')
    digest = hashlib.sha256()
    pos = 0
    counts = Counter()
    exceptions = []
    mismatch = []
    with Path(shard['source']).open('rb') as raw:
        for i,line in enumerate(raw):
            digest.update(line)
            row = orjson.loads(line)
            selected_index = row.get('target_message_index')
            n = sum(m['role'].lower()=='assistant' and bool((m.get('content') or '').strip() or m.get('tool_calls')) and
                    (selected_index is None or selected_index==j) for j,m in enumerate(row['messages']))
            if n!=1:
                exceptions.append([i,n])
            require(pos+n<=len(a),'target count exceeds original indices')
            actual = int(c[pos+n-1]+d[pos+n-1]-a[pos]) if n else 0
            if row['rendered_tokens']!=actual:
                mismatch.append([i,row['rendered_tokens'],actual])
            counts[n] += 1
            pos += n
    require(digest.hexdigest()==shard['sha256'] and pos==len(a)==shard['rows']
            and sum(counts.values())==shard['source_rows'],'input or target count mismatch')
    skipped = np.setdiff1d(np.arange(len(a)),take,assume_unique=True)
    return dict(directory=shard['directory'],source_sha256=shard['sha256'],inputs=sum(counts.values()),
                targets=len(a),selected=len(x),target_count_exceptions=exceptions,rendered_length_mismatches=mismatch,
                omitted_target_indices=skipped.tolist(),original_tokens=int((b+d).sum()),selected_tokens=int((y+w).sum()))


if __name__=='__main__':
    registry = HERE/'reservoir-lineage.json'
    shards = load(registry)['sources']['openbmb/UltraData-SFT-2605']['shards']
    with ProcessPoolExecutor(8) as pool:
        results = list(pool.map(check,shards))
    out = dict(reservoir_sha256=sha(registry),shards=results)
    path = HERE/'ultradata-target-counts.json.gz'
    temp = path.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(out))
    temp.replace(path)
    print({k:sum(r[k] for r in results) for k in ('inputs','targets','selected','original_tokens','selected_tokens')})
    print('Rendered length mismatches:',sum(len(r['rendered_length_mismatches']) for r in results))
