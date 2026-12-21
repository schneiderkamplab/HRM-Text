"""Reconcile residual native examples with uniquely matching trimmed publisher fields."""
from pathlib import Path
import gzip
import json
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(cache,numbers,duplicates=False):
    tokenizer=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    results=[]
    for number in numbers:
        stem=f'synth-{number:03d}'
        direct=load(HERE/(stem+'.json'))
        retrieved=load(HERE/(stem+'-retrieval.json'))
        remaining=set(range(direct['native_rows']))
        folder=DATA/'tokenized_dfm11'/direct['locator']
        a,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        for suffix,receipt in [('-seed-rows',direct),('-retrieval',retrieved)]:
            p=HERE/(stem+suffix+'.jsonl.gz')
            require(sha(p)==receipt['records_sha256'],'native receipt mismatch')
            with gzip.open(p) as f:
                for r in map(orjson.loads,f):
                    i=r['native_row']
                    remaining.remove(i)
                    base=r['start']-int(a[i])
        if not remaining:
            continue
        wanted={}
        for i in remaining:
            lo,mid,hi=base+int(a[i]),base+int(c[i]),base+int(c[i]+d[i])
            q,ans=tokenizer.decode_batch([backing[lo:mid].tolist(),backing[mid:hi].tolist()],skip_special_tokens=False)
            prefix,suffix='<|turn>user\n','<turn|>\n<|turn>model\n'
            if q.count(prefix)==1 and q.endswith(suffix) and ans.endswith('<turn|>\n'):
                wanted.setdefault((q.split(prefix)[1][:-len(suffix)],ans.removesuffix('<turn|>\n')),[]).append((i,lo,hi))
        p=cache/f'synth_{number:03d}.parquet'
        require(sha(p)==direct['source_sha256'],'publisher digest mismatch')
        matches={}
        j=0
        for batch in pq.ParquetFile(p).iter_batches(batch_size=512,columns=['query','synthetic_answer','synth_id','model','seed_license','query_seed_url','additional_seed_url']):
            for r in batch.to_pylist():
                key=((r.pop('query') or '').strip(),(r.pop('synthetic_answer') or '').strip())
                if key in wanted:
                    matches.setdefault(key,[]).append(dict(upstream_row=j,**r))
                j+=1
        for key,candidates in matches.items():
            if duplicates and len(candidates)>1:
                row=dict(candidates=candidates)
            elif not duplicates and len(candidates)==1:
                row=candidates[0]
                row.pop('additional_seed_url')
            else:
                continue
            results.extend(dict(shard=number,native_row=i,start=lo,end=hi,publisher_sha256=direct['source_sha256'],**row) for i,lo,hi in wanted[key])
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],shards=numbers,matches=results),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),[int(v) for v in sys.argv[2:] if v!="--duplicates"],"--duplicates" in sys.argv)
