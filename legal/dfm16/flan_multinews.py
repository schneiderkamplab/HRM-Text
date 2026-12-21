"""Reconcile native Multi-News targets and article passages against the publisher's dataset splits."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha, write_rows


def words(s):
    return re.findall(r'\w+',s.casefold())


def main(folder):
    register=load(folder/'register.json')
    require(register['repo']=='alexfabbri/multi_news' and len(register['files'])==4,'publisher register mismatch')
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'__task1291_multi_news_summarization.parquet' in line:
                r=orjson.loads(line)
                lo,hi=bases.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'disjoint native source')
                bases[r['locator']]=(lo,r['end'])
    require(len(bases)==2,'missing NI variants')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    native=defaultdict(list)
    scanned=0
    for name,(lo,hi) in bases.items():
        path=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(path/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        for i in range(len(a)):
            start,target,stop=lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i])
            text=tok.decode(backing[target:stop].tolist(),False).rstrip().removesuffix('<turn|>')
            answer=' '.join(words(text))
            if len(answer.split())>=32:
                native[answer].append((start,target,stop,name,i))
            scanned+=1
    matches=defaultdict(list)
    files={}
    for entry in register['files']:
        name=entry['path']
        path=folder/name.replace('/','__')
        files[name]=sha(path)
        require(files[name]==entry['lfs']['oid'],'publisher file mismatch')
        idx=0
        for batch in pq.ParquetFile(path).iter_batches(batch_size=128):
            for r in batch.to_pylist():
                key=' '.join(words(r['summary']))
                if key in native:
                    matches[key].append((name,idx,r['document']))
                idx+=1
    rows=[]
    counts,tokens=Counter(),Counter()
    for answer,occurrences in native.items():
        if len(matches.get(answer,[]))!=1:
            continue
        file,index,document=matches[answer][0]
        split=file.split('/')[1]
        fragments=[]
        for article in document.split('|||||'):
            terms=words(article)
            for i in range(0,len(terms)-39,40):
                fragments.append(' '.join(terms[i:i+40]))
        for start,target,end,locator,row in occurrences:
            prompt=' '+' '.join(words(tok.decode(backing[start:target].tolist(),False)))+' '
            overlap=next((v for v in fragments if ' '+v+' ' in prompt),None)
            if overlap:
                rows.append(dict(start=start,end=end,locator=locator,row=row,split=split,file=file,source_row=index,
                                 article_fragment_sha256=hashlib.sha256(overlap.encode()).hexdigest()))
                counts[split]+=1
                tokens[split]+=end-start
    out=HERE/'flan-multinews-ranges.jsonl.gz'
    write_rows(out,sorted(rows,key=lambda r:r['start']))
    print(json.dumps(dict(repository=register['repo'],revision=register['revision'],files=files,
                          records_sha256=sha(out),backing=load(HERE/'backing.json')['digest'],scanned=scanned,
                          matched_rows=counts,matched_tokens=tokens),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
