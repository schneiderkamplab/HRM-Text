"""Reconcile a pinned publisher SYNTH shard with the native DFM16 query and answer."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def pair(query, answer):
    return hashlib.sha256(orjson.dumps([query,answer])).digest()


def seed_witness(seed, text):
    # Fixed disjoint windows give a reproducible lower bound on copied passages.
    words = (text or '').split()
    for start in range(0,len(words)-15,16):
        fragment = ' '.join(words[start:start+16])
        if ' '+fragment+' ' in seed:
            return dict(word_offset=start,sha256=hashlib.sha256(fragment.encode()).hexdigest())
    return None


def main(path, number, blob_sha256):
    require(sha(path)==blob_sha256,'publisher blob changed')
    locator = f'SYNTH__synth_{number:03d}.parquet'
    source = pq.ParquetFile(path)
    fields = ['query','synthetic_answer','query_seed_text','synth_id','model','seed_license','query_seed_url','additional_seed_url']
    upstream = {}
    row_number = 0
    for batch in source.iter_batches(batch_size=512,columns=fields):
        for row in batch.to_pylist():
            query,answer = row.pop('query'),row.pop('synthetic_answer')
            key = pair(query,answer)
            seed = ' '+' '.join((row.pop('query_seed_text') or '').split())+' '
            for field,text in [('query',query),('answer',answer)]:
                witness = seed_witness(seed,text)
                if witness:
                    row[field+'_seed_witness'] = witness
            item = dict(upstream_row=row_number,**row)
            if key in upstream:
                item = None
            upstream[key] = item
            row_number += 1
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        needle = orjson.dumps(locator)
        base = next(orjson.loads(line)['start'] for line in stream if b'"locator":'+needle in line)
    folder = DATA/'tokenized_dfm11'/locator
    a,b,c,d = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
    require(np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = HERE/f'synth-{number:03d}-seed-rows.jsonl.gz'
    n = tokens = 0
    with out.with_suffix('.partial').open('wb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as stream:
        for i in range(len(a)):
            start,middle,end = base+int(a[i]),base+int(c[i]),base+int(c[i]+d[i])
            prompt,answer = tok.decode_batch([backing[start:middle].tolist(),backing[middle:end].tolist()],skip_special_tokens=False)
            prefix,suffix = '<|turn>user\n','<turn|>\n<|turn>model\n'
            if prompt.count(prefix)!=1 or not prompt.endswith(suffix) or not answer.endswith('<turn|>\n'):
                continue
            row = upstream.get(pair(prompt.split(prefix)[1][:-len(suffix)],answer.removesuffix('<turn|>\n')))
            if row:
                stream.write(orjson.dumps(dict(start=start,end=end,native_row=i,**row))+b'\n')
                n+=1
                tokens+=end-start
    out.with_suffix('.partial').replace(out)
    print(json.dumps(dict(locator=locator,backing=load(HERE/'backing.json')['digest'],source_sha256=blob_sha256,
                          upstream_rows=row_number,native_rows=len(a),matched_rows=n,matched_tokens=tokens,
                          records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
