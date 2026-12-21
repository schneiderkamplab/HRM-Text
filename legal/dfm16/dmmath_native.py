"""Reconcile DFM16 math token ranges with native target indices and source counts."""
import gzip
import json
from pathlib import Path

import numpy as np

from build import BACK, DATA, HERE, load, require


def main():
    owner = 'f00e07f7f45194eb97d05621'
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')
    rows = {r['file']: r for r in load(HERE/'dmmath-row-check.json')}
    extents = {}
    seen = set()
    shards = []
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for span in map(json.loads, stream):
            if span['component'] != owner:
                continue
            key = span['locator']
            if key in extents:
                require(extents[key]['end']==span['start'], 'noncontiguous math shard')
                extents[key]['end'] = span['end']
            else:
                extents[key] = span
    for span in extents.values():
        name = Path(span['source_file']).name
        source = rows[name]
        require(name not in seen and source['source_sha256'] == source['reconstructed_sha256'],
                'duplicate or unverified math source')
        seen.add(name)
        folder = DATA/'tokenized_dfm11'/span['locator']
        start, prompt, target, length, tokens = [
            np.load(folder/(k+'.npy'), mmap_mode='r')
            for k in ('inst_start', 'inst_len', 'resp_start', 'resp_len', 'tokens')]
        require(all(len(a)==source['rows'] for a in (start,prompt,target,length)), 'target count')
        require(np.all(prompt>0) and np.all(length>0), 'empty native field')
        require(start[0]==0 and np.array_equal(start+prompt,target) and
                np.array_equal(target[:-1]+length[:-1],start[1:]) and
                target[-1]+length[-1]==len(tokens), 'invalid native extents')
        lo,hi = span['start'],span['end']
        require(hi-lo==len(tokens), 'range length')
        for offset in range(0,len(tokens),1<<20):
            stop = min(offset+(1<<20),len(tokens))
            require(np.array_equal(tokens[offset:stop],backing[lo+offset:lo+stop]), 'token mismatch')
        shards.append(dict(file=name,start=lo,end=hi,rows=len(start),
                           max_example_tokens=int(np.max(prompt+length))))
    require(seen==set(rows),'missing math ranges')
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],shards=shards),indent=2))


if __name__ == '__main__':
    main()
