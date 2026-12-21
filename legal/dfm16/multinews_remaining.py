"""Resolve previously unmatched Multi-News rows using independent summary and article passages."""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import gzip
import hashlib
import json
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha, write_rows
from flan_multinews import words


def main(folder):
    prior=load(HERE/'flan-multinews.json')
    old=HERE/'flan-multinews-ranges.jsonl.gz'
    require(sha(old)==prior['records_sha256'],'prior matches changed')
    with gzip.open(old) as stream:
        known={r['start'] for r in map(orjson.loads,stream)}
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__task1291_multi_news_summarization.parquet' in line:
                r=orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    payload=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    parts=defaultdict(set)
    examples={}
    for name,base in bases.items():
        native=DATA/'tokenized_dfm11'/name
        a,c,d=[np.load(native/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        for i in range(len(a)):
            start,target,stop=base+int(a[i]),base+int(c[i]),base+int(c[i]+d[i])
            if start in known:
                continue
            prompt=words(tok.decode(payload[start:target].tolist(),False))
            response=words(tok.decode(payload[target:stop].tolist(),False).rstrip().removesuffix('<turn|>'))
            examples[start]=(stop,name,i,' '+' '.join(prompt)+' ',response)
            for pos in range(0,len(response)-15,16):
                parts[' '+' '.join(response[pos:pos+16])+' '].add(start)
    matcher=ahocorasick.Automaton()
    for key,ids in parts.items():
        matcher.add_word(key,ids)
    matcher.make_automaton()
    hits=defaultdict(list)
    for file,digest in prior['files'].items():
        path=folder/file.replace('/','__')
        require(sha(path)==digest,'publisher file changed')
        idx=0
        for batch in pq.ParquetFile(path).iter_batches(batch_size=128):
            for r in batch.to_pylist():
                summary=words(r['summary'])
                candidates={s for _,ids in matcher.iter(' '+' '.join(summary)+' ') for s in ids}
                if candidates:
                    fragments=[]
                    for article in r['document'].split('|||||'):
                        terms=words(article)
                        fragments.extend(' '.join(terms[i:i+40]) for i in range(0,len(terms)-39,10))
                    for s in candidates:
                        end,name,i,prompt,response=examples[s]
                        match=SequenceMatcher(None,response,summary,autojunk=False).find_longest_match()
                        if match.size<32:
                            continue
                        text=next((v for v in fragments if ' '+v+' ' in prompt),None)
                        if text:
                            excerpt=' '.join(response[match.a:match.a+match.size])
                            hits[s].append(dict(start=s,end=end,locator=name,row=i,split=file.split('/')[1],file=file,source_row=idx,
                                                target_words=len(response),matched_target_words=match.size,
                                                summary_fragment_sha256=hashlib.sha256(excerpt.encode()).hexdigest(),
                                                article_fragment_sha256=hashlib.sha256(text.encode()).hexdigest()))
                idx+=1
    rows=[v[0] for _,v in sorted(hits.items()) if len(v)==1]
    require(len(examples)+len(known)==prior['scanned'],'incomplete remaining row audit')
    out=HERE/'multinews-remaining-ranges.jsonl.gz'
    write_rows(out,rows)
    counts,tokens=Counter(),Counter()
    for r in rows:
        counts[r['split']]+=1
        tokens[r['split']]+=r['end']-r['start']
    print(json.dumps(dict(records_sha256=sha(out),prior_sha256=sha(old),backing=prior['backing'],reviewed=len(examples),
                          ambiguous=sum(len(v)>1 for v in hits.values()),matched_rows=counts,matched_tokens=tokens),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
