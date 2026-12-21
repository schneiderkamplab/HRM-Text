"""Reconcile native biography targets with WikiBio article and contributor-history IDs."""
from collections import Counter
from contextlib import ExitStack
import gzip
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def digest(text):
    return hashlib.sha256(b' '.join(text.split())).digest()


def main(archive, output=HERE):
    authors={}
    source_counts=Counter()
    with zipfile.ZipFile(archive) as z:
        license_digest=hashlib.sha256(z.read('wikipedia-biography-dataset/LICENSE.txt')).hexdigest()
        for code,split in enumerate(('train','valid','test')):
            prefix=f'wikipedia-biography-dataset/{split}/{split}.'
            with ExitStack() as stack:
                ids,urls,history,nums,sent=[stack.enter_context(z.open(prefix+k)) for k in ('id','url','contributors','nb','sent')]
                for identifier,url,credit,num in zip(ids,urls,history,nums,strict=True):
                    page=int(identifier)
                    require(url.strip().endswith(b'curid='+str(page).encode()) and credit.strip()==url.strip()+b'&action=history','article attribution mismatch')
                    lines=[next(sent).strip() for _ in range(int(num))]
                    source_counts[split]+=1
                    for text in {b' '.join(lines),b''.join(lines),lines[0]} if lines else ():
                        if len(text.split())<10:
                            continue
                        k=digest(text)
                        identity=(page,code)
                        if authors.setdefault(k,identity)!=identity:
                            authors[k]=None
                require(not sent.read(1),'orphan biography sentences')
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'__wiki_bio_who.parquet' in line:
                r=orjson.loads(line)
                if r['locator'].startswith('flan__t0_'):
                    lo,hi=bases.get(r['locator'],(r['start'],r['start']))
                    require(hi==r['start'],'disjoint WikiBio source')
                    bases[r['locator']]=(lo,r['end'])
    require(len(bases)==4,'missing WikiBio variants')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    all_ranges=[]
    counts,tokens=Counter(),Counter()
    scanned=0
    for name,(lo,hi) in sorted(bases.items()):
        folder=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        values=np.empty((len(a),4),dtype='<u8')
        kept=0
        for i in range(0,len(a),256):
            seq=[backing[lo+int(start):lo+int(start+length)].tolist() for start,length in zip(c[i:i+256],d[i:i+256])]
            for j,text in enumerate(tok.decode_batch(seq,skip_special_tokens=False),i):
                answer=text.rstrip().removesuffix('<turn|>').encode()
                hit=authors.get(digest(answer))
                if hit:
                    page,code=hit;start=lo+int(a[j]);end=lo+int(c[j]+d[j])
                    values[kept]=[start,end,page,code]
                    kept+=1;counts[code]+=1;tokens[code]+=end-start
        scanned+=len(a)
        all_ranges.append(values[:kept].copy())
    values=np.concatenate(all_ranges)
    values=values[np.argsort(values[:,0])]
    require(np.all(values[:-1,1]<=values[1:,0]),'overlapping native examples')
    out=output/'wikibio-targets.npy'
    np.save(out,values)
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],archive_sha256=sha(archive),license_sha256=license_digest,
                          columns=['start','end','wikipedia_page_id','split_code'],splits=['train','valid','test'],
                          ranges_sha256=sha(out),source_articles=source_counts,scanned_native_rows=scanned,
                          matched_rows=counts,matched_tokens=tokens,distinct_pages=len(np.unique(values[:,2]))),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
