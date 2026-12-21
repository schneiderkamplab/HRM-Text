"""Join WikiHop assignments to native row boundaries and count retained support coverage."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(cache,partial=False):
    source = HERE/'wikihop-source.json'
    ids = {}
    for spec in load(source)['shards']:
        split = spec['path'].split('/')[1]
        path = cache/(split+'.parquet')
        require(sha(path)==spec['sha256'],'publisher split changed')
        ids[split]=set(pq.read_table(path,columns=['id']).column('id').to_pylist())
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__wiki_hop_original_' in line:
                r=orjson.loads(line)
                if r['locator'].startswith('flan__t0_zs'):
                    bases.setdefault(r['locator'],r['start'])
    names=sorted(bases)
    require(len(names)==18,'variant count mismatch')
    index=HERE/'wikihop-zero-shot.jsonl.gz'
    if partial:
        names=[n for n in names if n.startswith('flan__t0_zsnoopt_')]
        if not index.exists():
            index=index.with_suffix('.partial')
    else:
        require(sha(index)==load(HERE/'wikihop-zero-shot.json')['records_sha256'],'index changed')
    totals=Counter()
    unmatched=[]
    variants={}
    with gzip.open(index) as stream:
        rows=map(orjson.loads,stream)
        ref=next(rows,None)
        for name in names:
            folder=DATA/'tokenized_dfm11'/name
            starts,resps,lens=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
            counts=Counter()
            for i,(start,mid,length) in enumerate(zip(starts,resps,lens,strict=True)):
                a=bases[name]+int(start)
                b=bases[name]+int(mid)
                c=b+int(length)
                if ref is None or ref[0]!=a:
                    unmatched.append([name,i,a,b,c])
                    kind='unmatched'
                else:
                    require(ref[:3]==[a,b,c] and ref[3],'native boundary mismatch')
                    for split,pid,mode in ref[3]:
                        require(pid in ids[split] and mode in ('complete','prefix'),'invalid source reference')
                    kind='+'.join(sorted({s+'_'+m for s,_,m in ref[3]}))
                    ref=next(rows,None)
                counts[kind+'_rows']+=1
                counts[kind+'_tokens']+=c-a
            variants[name]=counts
            totals.update(counts)
        if partial:
            require(ref and ref[0]>=bases[sorted(bases)[9]],'no evidence of following variant')
        else:
            require(ref is None,'unjoined source reference')
    stem='wikihop-zsnoopt-coverage' if partial else 'wikihop-zero-shot-coverage'
    result=dict(source_sha256=sha(source),variants=variants,counts=totals,unmatched=unmatched)
    if not partial:
        result['index_sha256']=sha(index)
    (HERE/(stem+'.json')).write_text(json.dumps(result)+'\n')
    print(totals)


if __name__=='__main__':
    main(Path(sys.argv[1]),'--no-options' in sys.argv[2:])
