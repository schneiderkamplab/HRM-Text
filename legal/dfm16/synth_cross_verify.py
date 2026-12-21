"""Reopen cited publisher records and verify every corroborating source digest and URL."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from synth_retrieval_sources import digest


def main(cache,numbers,listed_only=False,input_dir=HERE):
    refs=defaultdict(lambda:defaultdict(set))
    receipts={}
    totals=Counter()
    common=None
    for n in numbers:
        stem=f'synth-{n:03d}'
        path=input_dir/(stem+('-listed-candidates.json' if listed_only else '-cross-sources.json'))
        meta=load(path)
        blobs=meta['publisher_blobs']
        require(common is None or common==blobs,'inconsistent publisher snapshot')
        common=blobs
        index=path.with_suffix('.jsonl.gz')
        require(sha(index)==meta['records_sha256'],'source index changed')
        receipts[n]=sha(path)
        retrieval=HERE/(stem+'-retrieval.jsonl.gz')
        native=load(HERE/(stem+'-retrieval.json'))
        require(meta['backing']==native['backing'] and
                meta['retrieval_sha256']==sha(retrieval)==native['records_sha256'] and
                blobs[str(n)]==native['source_sha256'],'native retrieval evidence changed')
        listed={}
        offsets=set()
        with gzip.open(retrieval) as f:
            for record in map(orjson.loads,f):
                i=record['upstream_row']
                listed[i]=set((record['additional_seed_url'] or '').splitlines())|{record['query_seed_url']}
                offsets.update((i,*block) for block in record['blocks'])
        require(len(offsets)==meta['blocks'],'retrieval block count mismatch')
        if listed_only:
            with gzip.open(input_dir/(stem+'-cross-sources.jsonl.gz')) as f:
                prior={r['start'] for r in map(orjson.loads,f)}
        count=tokens=last=0
        with gzip.open(index) as f:
            for row in map(orjson.loads,f):
                require(last<=row['start']<row['end'],'overlapping document offsets')
                last=row['end']
                refs[row['source_shard']][row['source_row']].add((row['url'],row['seed_license'],row['source_text_sha256']))
                urls=listed[row['upstream_row']]
                require((row['upstream_row'],row['block'],row['start'],row['end']) in offsets and row['url'] in urls,
                        'attribution disagrees with native block or listed URLs')
                if listed_only:
                    require(row['start'] not in prior and row['url'] in urls and row['other_full_text_matches'],
                            'invalid listed candidate')
                    for alt in row['other_full_text_matches']:
                        require(alt['url'] not in urls,'competing listed source')
                        refs[alt['source_shard']][alt['source_row']].add((alt['url'],alt['seed_license'],row['source_text_sha256']))
                count+=1
                tokens+=row['end']-row['start']
        require(count==meta['counts']['verified_blocks'] and tokens==meta['counts']['verified_covering_tokens'],'coverage mismatch')
        totals.update(meta['counts'])
        totals['examined_blocks']+=meta['blocks']
    for n,wanted in refs.items():
        path=cache/f'synth_{n:03d}.parquet'
        if n==1 and not path.exists():
            path=Path('/var/tmp/dfm16-pleias-synth-001.parquet')
        require(sha(path)==common[str(n)],'publisher blob changed')
        pos=0
        for batch in pq.ParquetFile(path).iter_batches(batch_size=2048,columns=['query_seed_url','seed_license','query_seed_text']):
            end=pos+len(batch)
            for i in range(pos,end):
                if i in wanted:
                    r=batch.slice(i-pos,1).to_pylist()[0]
                    require(wanted.pop(i)=={(r['query_seed_url'],r['seed_license'],digest(r['query_seed_text']).hex())},
                            'publisher row disagrees with attribution')
            pos=end
        require(not wanted,'publisher row missing')
    print(json.dumps(dict(receipts=receipts,publisher_shards=len(common),counts=totals),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('numbers',type=int,nargs='+')
    parser.add_argument('--listed-only',action='store_true')
    parser.add_argument('--input-dir',type=Path,default=HERE)
    args=parser.parse_args()
    main(args.cache,args.numbers,args.listed_only,args.input_dir)
