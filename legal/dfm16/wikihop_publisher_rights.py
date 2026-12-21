"""Bind the WikiHop publisher grant to every FLAN WikiHop target and demonstration register."""
from collections import Counter
import gzip

import numpy as np
import orjson

from build import BACK,DATA,HERE,load,require,sha


def main():
    archive = load(HERE/'wikihop-archive-comparison.json')
    source = load(HERE/'wikihop-source.json')
    require(archive['source_sha256']==sha(HERE/'wikihop-source.json') and
            archive['grant']==source['distribution_notice'],'different grant or edition')
    locators = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'__wiki_hop_original_' in line:
                r = orjson.loads(line)
                name = r['locator']
                if name.startswith('flan__t0_'):
                    lo,hi = locators.get(name,(r['start'],r['start']))
                    require(hi==r['start'],'disjoint WikiHop shard')
                    locators[name] = lo,r['end']
    require(len(locators)==36,'incomplete variant set')
    bounds = {}
    coverage = {}
    for loc,(base,end) in locators.items():
        path = DATA/'tokenized_dfm11'/loc
        a,c,d = [np.load(path/(n+'.npy'),mmap_mode='r') for n in ('inst_start','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==end-base,'different physical extent')
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            bounds[base+int(lo)] = (base+int(mid),base+int(hi))
        coverage[loc] = dict(start=base,end=end,examples=len(a))
    evidence = {}
    kinds = Counter()
    for name in ('zero-shot','no-options-residual','options-residual','few-shot'):
        meta = HERE/('wikihop-'+name+'.json')
        index = HERE/('wikihop-'+name+'.jsonl.gz')
        evidence[meta.name] = sha(meta)
        evidence[index.name] = sha(index)
        rec = load(meta)
        require(rec['records_sha256']==evidence[index.name] and rec['source_sha256']==archive['source_sha256'],'source register changed')
        with gzip.open(index,'rb') as stream:
            for line in stream:
                lo,mid,hi,refs = orjson.loads(line)
                require(bounds.pop(lo,None)==(mid,hi),'duplicate or unmapped physical target')
                groups = refs if name=='few-shot' else [refs]
                require(groups and all(g and all(r[0]=='train' for r in g) for g in groups),'unbound training example')
                kinds[name] += 1
    require(not bounds and sum(kinds.values())==914929,'incomplete physical join')
    for n in ('wikihop-source.json','wikihop-archive-comparison.json','wikihop-few-shot-coverage.json','wikihop-zero-shot-summary.json'):
        evidence[n] = sha(HERE/n)
    result = dict(backing=load(HERE/'inventory/receipt.json')['backing'],grant=archive['grant'],
                  publisher=source['publisher'],archive_sha256=archive['archive_sha256'],evidence=evidence,
                  coverage=coverage,examples=sum(kinds.values()),tokens=sum(e-s for s,e in locators.values()))
    require(result['tokens']==1479070701,'physical coverage changed')
    (HERE/'wikihop-publisher-rights.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(result['examples'],result['tokens'])


if __name__=='__main__':
    main()
