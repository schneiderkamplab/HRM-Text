"""Reconcile every retained Terminal shard with every frozen epoch instruction and response."""
from collections import defaultdict
import gzip
import json

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha


def main():
    ranges=defaultdict(list)
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'"locator":"nemotron_terminal_corpus_native__' in line:
                r=orjson.loads(line)
                ranges[r['locator']].append((r['start'],r['end']))
    lineage=load(HERE/'terminal-lineage.json')
    names={'nemotron_terminal_corpus_native__'+name.replace('/','__') for name in lineage['files']}
    require(names|{name+':native' for name in names}==set(ranges),'missing Terminal corpus locator')
    names=sorted(ranges,key=lambda name:ranges[name][0][0])
    bounds=[]
    for name in names:
        parts=ranges[name]
        require(all(a[1]==b[0] for a,b in zip(parts,parts[1:])),'noncontiguous Terminal shard')
        lo,hi=parts[0][0],parts[-1][1]
        folder=DATA/('dfm15/native-reasoning-v2/tokenized' if name.endswith(':native') else 'tokenized_dfm11')
        tokens=np.load(folder/name.removesuffix(':native')/'tokens.npy',mmap_mode='r')
        require(hi-lo==len(tokens),'native shard length mismatch')
        bounds.append((lo,hi))
    low,high=np.asarray(bounds,dtype=np.int64).T
    require(np.all(high[:-1]<=low[1:]),'overlapping Terminal shards')
    epochs=[]
    for ep in load(BACK/'validated.json')['epochs']:
        folder=BACK/f"epoch_{ep['epoch']}"
        result={}
        for field in ('inst','resp'):
            starts,lengths=[np.load(folder/(field+'_'+key+'.npy'),mmap_mode='r') for key in ('start','len')]
            require(len(starts)==len(lengths)==ep['rows'],'epoch length mismatch')
            hits=np.zeros(len(low),dtype=np.int64)
            tokens=np.zeros_like(hits)
            for i in range(0,len(starts),1000000):
                a=starts[i:i+1000000].astype(np.int64)
                b=a+lengths[i:i+1000000]
                keep=(a<high[-1])&(b>low[0])&(b>a)
                a,b=a[keep],b[keep]
                left,right=high.searchsorted(a,side='right'),low.searchsorted(b,side='left')
                while np.any(left<right):
                    keep=left<right
                    a,b,left,right=a[keep],b[keep],left[keep],right[keep]
                    np.add.at(hits,left,1)
                    np.add.at(tokens,left,np.minimum(b,high[left])-np.maximum(a,low[left]))
                    left+=1
            result[field]=dict(intersections=int(hits.sum()),tokens=int(tokens.sum()),
                               per_shard=[[int(h),int(t)] for h,t in zip(hits,tokens)])
        epochs.append(dict(epoch=ep['epoch'],fields=result))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],validated_sha256=sha(BACK/'validated.json'),
                          lineage_sha256=sha(HERE/'terminal-lineage.json'),stored_tokens=int((high-low).sum()),
                          shards=dict(zip(names,bounds)),epochs=epochs),indent=2))


if __name__=='__main__':
    main()
