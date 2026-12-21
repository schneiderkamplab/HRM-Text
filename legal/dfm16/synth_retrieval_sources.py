"""Attribute retrieved blocks by full text against publisher records with explicit seed URLs."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha


def digest(text):
    return hashlib.sha256(text.strip().encode()).digest()


def main(path,number):
    stem=f'synth-{number:03d}'
    meta=load(HERE/(stem+'-retrieval.json'))
    rows_path=HERE/(stem+'-retrieval.jsonl.gz')
    require(sha(path)==meta['source_sha256'] and sha(rows_path)==meta['records_sha256'],'retrieval source digest mismatch')
    with gzip.open(rows_path) as f:
        rows={r['upstream_row']:r for r in map(orjson.loads,f)}
    seeds=defaultdict(set)
    blocks=[]
    source=pq.ParquetFile(path)
    i=0
    for batch in source.iter_batches(batch_size=512,columns=['query_seed_url','query_seed_text','seed_license','constraints']):
        for item in batch.to_pylist():
            seed=item['query_seed_text']
            if seed and item['query_seed_url']:
                seeds[digest(seed)].add((item['query_seed_url'],item['seed_license']))
            if i in rows:
                row=rows[i]
                documents=[(int(m[1]),m[2]) for m in re.finditer(r'<source_(\d+)>\s*(.*?)\s*</source_\1>',item['constraints'],re.S) if m[2]]
                for (n,text),(j,start,end) in zip(documents,row['blocks'],strict=True):
                    require(n==j,'source block numbering mismatch')
                    blocks.append((start,end,i,n,digest(text)))
            i+=1
    counts=Counter()
    out=HERE/(stem+'-retrieval-sources.jsonl.gz')
    with out.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for start,end,i,n,key in sorted(blocks):
            candidates=seeds.get(key,set())
            row=rows[i]
            listed=set((row['additional_seed_url'] or '').splitlines())|{row['query_seed_url']}
            if len(candidates)!=1:
                counts['ambiguous' if candidates else 'no_full_text_match']+=1
                continue
            url,license_name=next(iter(candidates))
            if url not in listed:
                counts['source_not_listed']+=1
                continue
            counts['verified_blocks']+=1
            counts['verified_covering_tokens']+=end-start
            counts['query_source' if url==row['query_seed_url'] else 'additional_source']+=1
            writer.write(orjson.dumps(dict(start=start,end=end,upstream_row=i,block=n,
                             url=url,seed_license=license_name,source_text_sha256=key.hex()))+b'\n')
    print(json.dumps(dict(backing=meta['backing'],publisher_sha256=meta['source_sha256'],
                          retrieval_sha256=meta['records_sha256'],blocks=len(blocks),counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),int(sys.argv[2]))
