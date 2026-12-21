"""Count frozen instructions retaining complete first turns with benchmark statements."""
from collections import Counter
import argparse
import gzip
import json

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha


def main(repair=False):
    categories={}
    evidence={}
    inputs=[('terminal-swe-leaderboard-repair','leaderboard'),('terminal-swe-dev-repair','development')] if repair else [
        ('terminal-swe-leaderboard','leaderboard'),('terminal-swe-dev-all','development')]
    for stem,name in inputs:
        path=HERE/(stem+'.jsonl.gz')
        evidence[stem]=sha(path)
        require(evidence[stem]==load(HERE/(stem+'.json'))['records_sha256'],'native match file changed')
        with gzip.open(path) as f:
            categories[name]={r['start']:r['first_turn_end'] for r in map(orjson.loads,f)
                              if name=='leaderboard' or any(file.startswith('SWE-bench_dev') for file,_ in r['sources'])}
    union=dict(categories['leaderboard'])
    for start,end in categories['development'].items():
        require(union.setdefault(start,end)==end,'inconsistent first-turn boundaries')
    categories['union']=union
    locator='nemotron_terminal_corpus_native__dataset_adapters__swe.parquet'
    shard=DATA/('dfm15/native-reasoning-v2/tokenized' if repair else 'tokenized_dfm11')/locator
    if repair:
        locator+=':native'
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        start=next(orjson.loads(line)['start'] for line in f if b'"locator":'+orjson.dumps(locator) in line)
    end=start+len(np.load(shard/'tokens.npy',mmap_mode='r'))
    shard_hits=[]
    results=[]
    for epoch in load(BACK/'validated.json')['epochs']:
        folder=BACK/f"epoch_{epoch['epoch']}"
        a,b=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len')]
        require(len(a)==len(b)==epoch['rows'],'incomplete epoch')
        for field in ('inst','resp'):
            x,y=[np.load(folder/(field+'_'+key+'.npy'),mmap_mode='r') for key in ('start','len')]
            hits=0
            for i in range(0,len(x),1000000):
                lo=x[i:i+1000000].astype(np.int64)
                hi=lo+y[i:i+1000000]
                hits+=int(np.sum((lo<end)&(hi>start)&(hi>lo)))
            shard_hits.append(dict(epoch=epoch['epoch'],field=field,intersections=hits))
        for category,bounds in categories.items():
            low,high=np.asarray(sorted(bounds.items()),dtype=np.int64).T
            seen=Counter()
            intersecting=0
            for i in range(0,len(a),1000000):
                x=a[i:i+1000000].astype(np.int64)
                y=x+b[i:i+1000000]
                near=(x<high[-1])&(y>low[0])&(y>x)
                intersecting+=int(np.sum(low.searchsorted(y[near],side='left')>high.searchsorted(x[near],side='right')))
                x,y=x[near],y[near]
                j=high.searchsorted(x,side='right')
                stop=low.searchsorted(y,side='left')
                require(np.all(stop-j<=1),'instruction intersects multiple native turns')
                for k in j[(j<stop)&(x<=low[j])&(y>=high[j])]:
                    seen[int(k)]+=1
            results.append(dict(epoch=epoch['epoch'],category=category,occurrences=sum(seen.values()),
                                distinct=len(seen),intersecting_instructions=intersecting,first_turn_tokens=sum(int(high[k]-low[k])*v for k,v in seen.items())))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],validated_sha256=sha(BACK/'validated.json'),
                          records=evidence,physical_union_rows=len(union),physical_union_tokens=sum(e-s for s,e in union.items()),
                          epochs=results,shard=[start,end],shard_intersections=shard_hits),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--repair',action='store_true')
    main(parser.parse_args().repair)
