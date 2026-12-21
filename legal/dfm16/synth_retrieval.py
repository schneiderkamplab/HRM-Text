"""Recover complete retrieval-augmented prompts and bound their embedded source text."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from synth_shard_sources import pair


def main(path,number):
    stem=f'synth-{number:03d}'
    receipt=load(HERE/(stem+'.json'))
    require(sha(path)==receipt['source_sha256'],'publisher digest mismatch')
    source=HERE/(stem+'-seed-rows.jsonl.gz')
    require(sha(source)==receipt['records_sha256'],'native receipt mismatch')
    folder=DATA/'tokenized_dfm11'/receipt['locator']
    a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
    covered=np.zeros(len(a),dtype=bool)
    base=None
    with gzip.open(source) as stream:
        for row in map(orjson.loads,stream):
            i=row['native_row']
            if base is None:
                base=row['start']-int(a[i])
            covered[i]=True
            require(row['start']==base+int(a[i]),'inconsistent backing offset')
    upstream={}
    fields=['exercise','query','synthetic_answer','constraints','query_seed_text','query_seed_url','additional_seed_url','seed_license','synth_id','model']
    index=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=512,columns=fields):
        for row in batch.to_pylist():
            if row['exercise']=='rag' and isinstance(row['constraints'],str):
                key=pair(row['query']+row['constraints'],row['synthetic_answer'])
                upstream[key]=None if key in upstream else (index,row)
            index+=1
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    counts=Counter()
    out=HERE/(stem+'-retrieval.jsonl.gz')
    with out.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for i in np.flatnonzero(~covered):
            start,middle,end=base+int(a[i]),base+int(c[i]),base+int(c[i]+d[i])
            ids=backing[start:middle].tolist()
            prompt,answer=tok.decode_batch([ids,backing[middle:end].tolist()],skip_special_tokens=False)
            prefix,suffix='<|turn>user\n','<turn|>\n<|turn>model\n'
            if prompt.count(prefix)!=1 or not prompt.endswith(suffix) or not answer.endswith('<turn|>\n'):
                continue
            offset=prompt.index(prefix)+len(prefix)
            hit=upstream.get(pair(prompt[offset:-len(suffix)],answer.removesuffix('<turn|>\n')))
            if not hit:
                continue
            idx,row=hit
            enc=tok.encode(prompt,add_special_tokens=False)
            require(enc.ids==ids,'native retrieval prompt roundtrip mismatch')
            ends=np.asarray([y for _,y in enc.offsets]); starts=np.asarray([x for x,_ in enc.offsets])
            blocks=[]
            offset+=len(row['query'])
            for m in re.finditer(r'<source_(\d+)>\s*(.*?)\s*</source_\1>',row['constraints'],re.S):
                lo,hi=m.span(2)
                if lo==hi:
                    continue
                left=int(ends.searchsorted(offset+lo,side='right'))
                right=int(starts.searchsorted(offset+hi))
                require(m[2] in tok.decode(ids[left:right],skip_special_tokens=False),'source block token mismatch')
                blocks.append([int(m[1]),start+left,start+right])
            require(all(x[2]<=y[1] for x,y in zip(blocks,blocks[1:])),'overlapping retrieval blocks')
            counts['matched_rows']+=1
            counts['matched_row_tokens']+=end-start
            counts['blocks']+=len(blocks)
            counts['tokens_covering_blocks']+=sum(hi-lo for _,lo,hi in blocks)
            record=dict(start=start,end=end,native_row=int(i),upstream_row=idx,blocks=blocks,
                        **{k:row[k] for k in ('synth_id','model','seed_license','query_seed_url','additional_seed_url')})
            writer.write(orjson.dumps(record)+b'\n')
    print(json.dumps(dict(backing=receipt['backing'],source_sha256=receipt['source_sha256'],prior_matches_sha256=sha(source),
                          scanned=int((~covered).sum()),counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),int(sys.argv[2]))
