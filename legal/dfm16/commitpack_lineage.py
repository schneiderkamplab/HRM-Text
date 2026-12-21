"""Reconcile CommitPackFT targets with revision-pinned code, repository and license records."""
import gzip
import hashlib
import json
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import sys

import numpy as np
import orjson

from build import BACK, DATA, HERE, ROOT, load, require, sha
sys.path.insert(0,str(ROOT))
from scripts.dfm16_decision_adapters import adapt


def main():
    source = next(r for r in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if r['repo_id']=='bigcode/commitpackft')
    folder = DATA/'dfm16/decisions-v1'/source['name']
    omitted = {(r['file'],r['row']) for line in (folder/'rejected.jsonl').read_bytes().splitlines()
               if (r:=orjson.loads(line))}
    shards = sorted((folder/'input/direct').glob('*.jsonl'))
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    extents = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            r = orjson.loads(line)
            if r['stage']=='dfm16' and source['name'] in r['locator']:
                bounds = extents.setdefault(Path(r['locator']).name,[r['start'],r['start']])
                require(bounds[1]==r['start'],'disjoint CommitPack shard')
                bounds[1]=r['end']
    require(set(extents)=={p.name for p in shards},'missing CommitPack shard')
    arrays = []
    for path in shards:
        native = folder/'tokenized/direct'/path.name
        a,b,c,d,payload = [np.load(native/(k+'.npy'),mmap_mode='r') for k in
                           ('inst_start','inst_len','resp_start','resp_len','tokens')]
        lo,hi = extents[path.name]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and
                np.array_equal(c[:-1]+d[:-1],a[1:]) and np.array_equal(backing[lo:hi],payload),
                'physical payload or row extents mismatch')
        arrays.append((a+lo,c+d+lo))
    rows,tokens = Counter(),Counter()
    repositories = set()
    licenses = {}
    runs = [[] for _ in shards]
    retained = total = 0
    with ExitStack() as stack:
        streams = [stack.enter_context(p.open('rb')) for p in shards]
        for file in source['files']:
            digest = hashlib.sha256()
            with (Path(source['local_snapshot'])/file['path']).open('rb') as raw:
                for index,line in enumerate(raw):
                    digest.update(line)
                    total+=1
                    if (file['path'],index) in omitted:
                        continue
                    row = orjson.loads(line)
                    pos,shard = divmod(retained,len(streams))
                    kept = orjson.loads(streams[shard].readline())
                    prov = kept['provenance']
                    expected, = adapt(source['repo_id'],row,str(index))
                    require(kept['messages']==expected['messages'] and prov['source_row']==index and
                            prov['source_file']==file['path'] and prov['source_file_sha256']==file['sha256']
                            and prov['revision']==source['revision'] and prov['source_license']==row['license'],
                            'conversion or row license mismatch')
                    require(row['commit'] and row['repos'],'missing commit or repository')
                    repositories.update(row['repos'].split(','))
                    starts,ends = arrays[shard]
                    code = licenses.setdefault(row['license'],len(licenses))
                    history = runs[shard]
                    if history and history[-1][2]==code:
                        history[-1][1]=int(ends[pos])
                    else:
                        history.append([int(starts[pos]),int(ends[pos]),code])
                    rows[row['license']]+=1
                    tokens[row['license']]+=int(ends[pos]-starts[pos])
                    retained+=1
            require(digest.hexdigest()==file['sha256'],'acquisition mismatch')
        require(all(not f.read(1) for f in streams) and retained==sum(len(a) for a,b in arrays)
                and total-retained==len(omitted),'incomplete conversion')
    range_file = HERE/'commitpack-ranges.npy'
    np.save(range_file,np.array([run for shard in runs for run in shard],dtype='<u8'))
    print(json.dumps(dict(licenses=list(licenses),ranges_sha256=sha(range_file),backing=load(HERE/'backing.json')['digest'],revision=source['revision'],
                          files=len(source['files']),source_rows=total,retained_rows=retained,
                          repositories=len(repositories),rows_by_license=rows,tokens_by_license=tokens),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main()
