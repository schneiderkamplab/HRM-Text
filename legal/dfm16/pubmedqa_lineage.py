"""Reconcile each retained PubMedQA conversion with its abstract, PMID and backing extent."""
from contextlib import ExitStack
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import BACK, DATA, HERE, ROOT, load, require, sha
sys.path.insert(0,str(ROOT))
from scripts.dfm16_decision_adapters import adapt


def main():
    source = next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if s['repo_id']=='qiaojin/PubMedQA')
    folder = DATA/'dfm16/decisions-v1'/source['name']
    shards = sorted((folder/'input/direct').glob('*.jsonl'))
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'dfm16_qiaojin_pubmedqa/tokenized' in line:
                row = orjson.loads(line)
                name=Path(row['locator']).name
                require(bases.setdefault(name,row['shard_start'])==row['shard_start'],'inconsistent shard')
    require(set(bases)=={p.name for p in shards},'incomplete native shards')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    extents=[]
    for path in shards:
        native=folder/'tokenized/direct'/path.name
        a,b,c,d,payload=[np.load(native/(k+'.npy'),mmap_mode='r') for k in
                         ('inst_start','inst_len','resp_start','resp_len','tokens')]
        base=bases[path.name]
        require(a[0]==0 and c[-1]+d[-1]==len(payload) and np.array_equal(a+b,c) and
                np.array_equal(c[:-1]+d[:-1],a[1:]) and np.array_equal(backing[base:base+len(payload)],payload),
                'backing mismatch')
        extents.append((base+a.astype(np.uint64),base+c.astype(np.uint64)+d))
    with (folder/'rejected.jsonl').open('rb') as f:
        rejected={(r['file'],r['row']) for r in map(orjson.loads,f)}
    ranges=[]
    skipped=set()
    with ExitStack() as stack:
        streams=[stack.enter_context(p.open('rb')) for p in shards]
        for entry in source['files']:
            path=Path(source['local_snapshot'])/entry['path']
            require(sha(path)==entry['sha256'],'acquisition mismatch')
            i=0
            for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
                for raw in batch.to_pylist():
                    key=(entry['path'],i)
                    i+=1
                    if key in rejected:
                        skipped.add(key)
                        continue
                    pos,shard=divmod(len(ranges),len(streams))
                    row=orjson.loads(streams[shard].readline())
                    prov=row['provenance']
                    expected,=adapt(source['repo_id'],raw,str(key[1]))
                    require((prov['source_file'],prov['source_row'])==key and prov['source_file_sha256']==entry['sha256']
                            and prov['revision']==source['revision'] and row['messages']==expected['messages'],'retained conversion mismatch')
                    starts,ends=extents[shard]
                    ranges.append((int(starts[pos]),int(ends[pos]),raw['pubid']))
        require(skipped==rejected and all(not f.read(1) for f in streams) and
                sum(len(a) for a,b in extents)==len(ranges),'incomplete conversion')
    index=HERE/'pubmedqa-article-ranges.npy'
    values=np.asarray(sorted(ranges),dtype='<u8')
    require(np.all(values[:-1,1]==values[1:,0]) and len(set(values[:,2]))==len(values),'ambiguous extent or PMID')
    np.save(index,values)
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],revision=source['revision'],
                          ranges_sha256=sha(index),columns=['start','end','pmid'],rows=len(values),omitted=len(skipped),
                          tokens=int(values[-1,1]-values[0,0])),indent=2))


if __name__=='__main__':
    main()
