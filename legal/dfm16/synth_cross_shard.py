"""Find independently corroborated source URLs for full retrieved texts across publisher shards."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import sys
import sqlite3

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from synth_retrieval_sources import digest


def main(original,cache,number,listed_only=False,output=HERE):
    stem=f'synth-{number:03d}'
    meta=load(HERE/(stem+'-retrieval.json'))
    rows_path=HERE/(stem+'-retrieval.jsonl.gz')
    require(sha(original)==meta['source_sha256'] and sha(rows_path)==meta['records_sha256'],'retrieval digest mismatch')
    with gzip.open(rows_path) as f:
        rows={r['upstream_row']:r for r in map(orjson.loads,f)}
    blocks=[]
    i=0
    for batch in pq.ParquetFile(original).iter_batches(batch_size=512,columns=['constraints']):
        for item in batch.to_pylist():
            if i in rows:
                docs=[(int(m[1]),digest(m[2])) for m in re.finditer(r'<source_(\d+)>\s*(.*?)\s*</source_\1>',item['constraints'],re.S) if m[2]]
                for (n,key),(j,start,end) in zip(docs,rows[i]['blocks'],strict=True):
                    require(n==j,'source block mismatch')
                    blocks.append((start,end,i,n,key))
            i+=1
    wanted={r[-1] for r in blocks}
    evidence=defaultdict(dict)
    if cache.is_file():
        db=sqlite3.connect(f'{cache.resolve().as_uri()}?mode=ro',uri=True)
        db.execute('BEGIN')
        blobs=dict(db.execute('SELECT shard,sha FROM shards ORDER BY shard'))
        require(number in blobs,'original shard missing from seed catalogue')
        for shard,blob in blobs.items():
            require(blob==load(HERE/f'synth-{shard:03d}.json')['source_sha256'],'catalogue blob mismatch')
        for key in wanted:
            for url,license_name,shard,i in db.execute(
                    'SELECT url,license,shard,publisher_row FROM seeds WHERE digest=?',(key,)):
                evidence[key][url,license_name]=(shard,i)
        db.close()
    else:
        sources={number:original}
        for path in sorted(cache.glob('synth_*.parquet')):
            shard=int(path.stem.split('_')[1])
            if (HERE/f'synth-{shard:03d}.json').exists():
                sources[shard]=path
        blobs={}
        for shard,path in sorted(sources.items()):
            blob=sha(path)
            require(blob==load(HERE/f'synth-{shard:03d}.json')['source_sha256'],'publisher digest mismatch')
            blobs[shard]=blob
            i=0
            for batch in pq.ParquetFile(path).iter_batches(batch_size=1024,columns=['query_seed_url','query_seed_text','seed_license']):
                for item in batch.to_pylist():
                    key=digest(item['query_seed_text'] or '')
                    if key in wanted and item['query_seed_url']:
                        evidence[key].setdefault((item['query_seed_url'],item['seed_license']),(shard,i))
                    i+=1
    out=output/(stem+('-listed-candidates.jsonl.gz' if listed_only else '-cross-sources.jsonl.gz'))
    counts=Counter()
    with out.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for start,end,i,n,key in sorted(blocks):
            candidates=evidence[key]
            row=rows[i]
            listed=set((row['additional_seed_url'] or '').splitlines())|{row['query_seed_url']}
            alternatives=[]
            if listed_only:
                if len(candidates)<2:
                    continue
                alternatives=[dict(url=u,seed_license=lic,source_shard=s,source_row=j)
                              for (u,lic),(s,j) in sorted(candidates.items()) if u not in listed]
                candidates={k:v for k,v in candidates.items() if k[0] in listed}
                if len(candidates)!=1:
                    counts['multiple_listed_matches' if candidates else 'no_listed_match']+=1
                    continue
            if len(candidates)!=1:
                counts['ambiguous' if candidates else 'no_full_text_match']+=1
                continue
            (url,license_name),(shard,source_row)=next(iter(candidates.items()))
            if url not in listed:
                counts['source_not_listed']+=1
                continue
            counts['verified_blocks']+=1
            counts['verified_covering_tokens']+=end-start
            writer.write(orjson.dumps(dict(start=start,end=end,upstream_row=i,block=n,url=url,
                       seed_license=license_name,source_shard=shard,source_row=source_row,source_text_sha256=key.hex(),
                       **({'other_full_text_matches':alternatives} if listed_only else {})))+b'\n')
    print(json.dumps(dict(backing=meta['backing'],retrieval_sha256=sha(rows_path),publisher_blobs=blobs,
                          blocks=len(blocks),counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),sys.argv[4:]==['--listed-only'])
