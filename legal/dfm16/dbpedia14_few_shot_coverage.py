"""Reconcile few-shot examples and index the questions needing source review."""
from collections import Counter
import gzip
import json

import numpy as np
import orjson

from build import BACK, DATA, HERE, load, require, sha


def main():
    receipt = load(HERE/'dbpedia14-few-shot-abstracts.json')
    index = HERE/'dbpedia14-few-shot-abstracts.jsonl.gz'
    require(sha(index)==receipt['records_sha256'] and receipt['backing']==load(HERE/'backing.json')['digest'],
            'few-shot bindings changed')
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__dbpedia_14_' in line:
                r = orjson.loads(line)
                if r['locator'] in receipt['variants']:
                    bases.setdefault(r['locator'],r['start'])
    require(set(bases)==set(receipt['variants']),'variant coverage mismatch')
    totals = Counter()
    exceptions = []
    with gzip.open(index) as stream:
        records = map(orjson.loads,stream)
        for name,base in sorted(bases.items()):
            folder = DATA/'tokenized_dfm11'/name
            starts,resps,lens = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
            summary = receipt['variants'][name]
            counts = Counter(scanned=len(starts))
            for i,(start,mid,length) in enumerate(zip(starts,resps,lens,strict=True)):
                a,b,c,refs = next(records)
                require(a==base+int(start) and b==base+int(mid) and c==b+int(length),'native address mismatch')
                review = []
                for j,hits in enumerate(refs):
                    require(all(s in ('train','test') and 0<=k<(560000 if s=='train' else 70000) for s,k in hits),'invalid publisher index')
                    splits = {s for s,k in hits}
                    role = 'active' if j==len(refs)-1 else 'demo'
                    counts[role+'_'+('+'.join(sorted(splits)) or 'unresolved')] += 1
                    if not hits or 'test' in splits:
                        review.append([j,hits])
                if refs and all(refs):
                    counts['fully_matched_examples'] += 1
                    counts['fully_matched_tokens'] += c-a
                if review or not refs:
                    exceptions.append(dict(locator=name,native_row=i,bounds=[a,b,c],questions=len(refs),review=review))
            require(counts==Counter(summary),'variant count mismatch')
            totals.update(counts)
        require(next(records,None) is None,'unjoined few-shot records')
    (HERE/'dbpedia14-few-shot-review.json').write_text(json.dumps(dict(records_sha256=sha(index),counts=totals,examples=exceptions))+'\n')
    print(totals,len(exceptions))


if __name__=='__main__':
    main()
