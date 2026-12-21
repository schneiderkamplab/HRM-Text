"""Check Quoref references against the article register and native example indexes."""
from collections import Counter
import gzip
import json
import sys

import numpy as np
import orjson

from build import DATA, HERE, load, require, sha


def main(strict=False,few=False):
    stem='quoref-zero-shot-strict' if strict else 'quoref-zero-shot'
    if few:
        stem='quoref-few-shot'
    index=HERE/(stem+'.jsonl.gz')
    receipt=load(HERE/(stem+'.json'))
    require(sha(index)==receipt['records_sha256'],'Quoref assignment index changed')
    register=HERE/'quoref-article-register.jsonl.gz'
    require(sha(register)==load(HERE/'quoref-article-register.json')['register_sha256'],'article register changed')
    contexts={}
    for art in map(orjson.loads,gzip.open(register)):
        for ctx in art['contexts']:
            contexts[art['split'],ctx['context_id']]=(art['source_url'],set(ctx['question_ids']))
    bases={}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if b'__quoref_' in line:
            r=orjson.loads(line)
            if r['locator'] in receipt['variants']:
                bases.setdefault(r['locator'],r['start'])
    require(len(bases)==22,'missing variants')
    totals=Counter()
    residual=[]
    dev=[]
    urls=set()
    with gzip.open(index) as stream:
        assigned=map(orjson.loads,stream)
        ref=next(assigned,None)
        for name,base in sorted(bases.items()):
            folder=DATA/'tokenized_dfm11'/name
            starts,resps,lens=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
            require(len(starts)==receipt['variants'][name]['scanned'],'scanned count mismatch')
            for i,(start,mid,length) in enumerate(zip(starts,resps,lens,strict=True)):
                a,b,c=base+int(start),base+int(mid),base+int(mid)+int(length)
                if few:
                    require(ref is not None and ref[:3]==[a,b,c],'few-shot boundary mismatch')
                    totals['rows']+=1
                    totals['tokens']+=c-a
                    if not ref[3] or not all(ref[3]):
                        residual.append([name,i,a,b,c,[j for j,h in enumerate(ref[3]) if not h]])
                    else:
                        totals['fully_assigned_rows']+=1
                        totals['fully_assigned_tokens']+=c-a
                    for j,group in enumerate(ref[3]):
                        articles=set()
                        for split,cid,qid,mode in group:
                            url,questions=contexts[split,cid]
                            require((qid is None and '_Guess_Title_For_Context' in name) or qid in questions,'invalid task reference')
                            articles.add(url)
                            urls.add(url)
                        role='active' if j+1==len(ref[3]) else 'demo'
                        splits={r[0] for r in group}
                        totals[role+'_'+('+'.join(sorted(splits)) or 'unresolved')]+=1
                        totals[role+'_multiple_articles']+=len(articles)>1
                        if 'dev' in splits:
                            dev.append([a,b,c,j,group])
                    ref=next(assigned,None)
                    continue
                if ref is None or ref[0]!=a:
                    key='unmatched'
                    residual.append([name,i,a,b,c])
                else:
                    require(ref[:3]==[a,b,c] and ref[3],'physical interval mismatch')
                    for split,cid,qid,mode in ref[3]:
                        url,questions=contexts[split,cid]
                        require((qid is None and '_Guess_Title_For_Context' in name) or qid in questions,'question provenance mismatch')
                        urls.add(url)
                    key='+'.join(sorted({s+'_'+m for s,cid,qid,m in ref[3]}))
                    if any(s=='dev' for s,*_ in ref[3]):
                        dev.append(ref)
                    ref=next(assigned,None)
                totals[key+'_examples']+=1
                totals[key+'_tokens']+=c-a
        require(ref is None,'unjoined assignment')
    out=dict(assignment_sha256=sha(index),article_register_sha256=sha(register),unique_source_urls=len(urls),totals=totals,unmatched=residual,development=dev)
    (HERE/(stem+'-coverage.json')).write_text(json.dumps(out)+'\n')
    print(totals,len(urls))


if __name__=='__main__':
    main('--strict' in sys.argv[1:],'--few-shot' in sys.argv[1:])
