"""Reconcile each emitted abstract reference with its native example boundaries."""
from collections import Counter
import gzip
import json

import numpy as np
import orjson

from build import DATA, HERE, load, require, sha


def main():
    receipt = load(HERE/'dbpedia14-zero-shot-abstracts.json')
    index = HERE/'dbpedia14-zero-shot-abstracts.jsonl.gz'
    require(sha(index)==receipt['records_sha256'],'abstract index changed')
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__dbpedia_14_' in line:
                r = orjson.loads(line)
                if r['locator'] in receipt['variants']:
                    bases.setdefault(r['locator'],r['start'])
    require(set(bases)==set(receipt['variants']),'variant missing')
    counts = Counter()
    residual = []
    cross_split = []
    with gzip.open(index) as stream:
        refs = map(orjson.loads,stream)
        ref = next(refs,None)
        for name,base in sorted(bases.items()):
            folder = DATA/'tokenized_dfm11'/name
            starts,resps,lens = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
            require(len(starts)==receipt['variants'][name]['scanned'],'scanned count mismatch')
            for i,(lo,mid,length) in enumerate(zip(starts,resps,lens,strict=True)):
                a,b,c = base+int(lo),base+int(mid),base+int(mid)+int(length)
                if ref is None or ref[0]!=a:
                    residual.append([name,i,a,b,c])
                    kind = 'unmatched'
                else:
                    require(ref[:3]==[a,b,c] and ref[3],'native reference mismatch')
                    sources = ref[3]
                    require(all(s in ('train','test') and 0<=j<(560000 if s=='train' else 70000) for s,j in sources),'invalid publisher row')
                    splits = {s for s,j in sources}
                    if len(splits)>1:
                        kind = 'mixed_split'
                        cross_split.append(ref)
                    else:
                        kind = splits.pop()+('_unique' if len(sources)==1 else '_multiple')
                    ref = next(refs,None)
                counts[kind+'_examples']+=1
                counts[kind+'_tokens']+=c-a
        require(ref is None,'unjoined source reference')
    result = dict(records_sha256=sha(index),counts=counts,mixed_split=cross_split,unmatched=residual)
    (HERE/'dbpedia14-zero-shot-abstract-coverage.json').write_text(json.dumps(result)+'\n')
    print(counts)


if __name__=='__main__':
    main()
