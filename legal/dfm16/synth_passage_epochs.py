"""Measure intersections of physical seed passages with frozen epoch instruction and response fields."""
from collections import Counter
import argparse
from pathlib import Path
import gzip
import json

import numpy as np
import orjson

from build import BACK, HERE, load, require, sha


def main(retrieval=False,summary_path=None):
    summary_path = summary_path or HERE/('synth-retrieval-summary.json' if retrieval else 'synth-passage-summary.json')
    summary = load(summary_path)
    bounds = []
    receipts = ({stem:r['receipt_sha256'] for stem,r in summary['shards'].items()} if retrieval
                else summary['shard_receipts'])
    for stem,digest in receipts.items():
        receipt = HERE/(stem+('-retrieval.json' if retrieval else '-passages.json'))
        index = receipt.with_suffix('.jsonl.gz')
        require(sha(receipt)==digest and sha(index)==load(receipt)['records_sha256'],'passage source changed')
        with gzip.open(index) as f:
            if retrieval:
                bounds.extend((lo,hi) for r in map(orjson.loads,f) for _,lo,hi in r['blocks'])
            else:
                bounds.extend((r['start'],r['end']) for r in map(orjson.loads,f))
    low,high = np.asarray(bounds,dtype=np.int64).T
    require(np.all(low<high) and np.all(high[:-1]<=low[1:]),'invalid passage index')
    if retrieval:
        require(len(low)==summary['totals']['document_blocks'] and int((high-low).sum())==summary['totals']['block_tokens'],
                'retrieval inventory mismatch')
    results = intersections(low,high)
    print(json.dumps(dict(backing=summary['backing'],shards=summary['shards_verified'],passages=len(low),
                          passage_summary_sha256=sha(summary_path),validated_sha256=sha(BACK/'validated.json'),
                          epochs=results),indent=2))


def intersections(low,high):
    results = []
    for epoch in load(BACK/'validated.json')['epochs']:
        folder = BACK/f"epoch_{epoch['epoch']}"
        counts = Counter()
        seen = np.zeros(len(low),dtype=bool)
        for field in ('inst','resp'):
            starts,lengths = [np.load(folder/(field+'_'+key+'.npy'),mmap_mode='r') for key in ('start','len')]
            require(len(starts)==len(lengths)==epoch['rows'],'epoch length mismatch')
            for pos in range(0,len(starts),1_000_000):
                x = starts[pos:pos+1_000_000].astype(np.int64)
                y = x+lengths[pos:pos+1_000_000]
                keep = (x<high[-1]) & (y>low[0]) & (x<y)
                x,y = x[keep],y[keep]
                left = high.searchsorted(x,side='right')
                right = low.searchsorted(y,side='left')
                while np.any(left<right):
                    keep = left<right
                    x,y,left,right = x[keep],y[keep],left[keep],right[keep]
                    lengths_hit = np.minimum(y,high[left])-np.maximum(x,low[left])
                    require(np.all(lengths_hit>0),'empty passage intersection')
                    counts[field+'_tokens']+=int(lengths_hit.sum())
                    counts[field+'_complete']+=int(np.sum(lengths_hit==high[left]-low[left]))
                    counts[field+'_intersections']+=len(left)
                    seen[left]=True
                    left+=1
        results.append(dict(epoch=epoch['epoch'],distinct_passages=int(seen.sum()),**counts))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--retrieval',action='store_true')
    parser.add_argument('--summary',type=Path)
    args=parser.parse_args()
    main(args.retrieval,args.summary)
