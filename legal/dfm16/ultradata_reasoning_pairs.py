"""Reconcile both retained assistant fields against native MiroMind and Cascade responses."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from miromind_trace_sources import parts
from ultradata_cascade import LABEL as CASCADE
from ultradata_miromind import LABEL as MIRO, digest


def accepted(shard):
    runs = iter(shard['source_label_runs'])
    change = next(runs,None)
    checksum = hashlib.sha256()
    rows = []
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            if change and change[0]==i:
                label = change[1]
                change = next(runs,None)
            if label not in {MIRO,CASCADE}:
                continue
            msgs = orjson.loads(line)['messages']
            q, = [m['content'] for m in msgs if m['role']=='user']
            m, = [m for m in msgs if m['role']=='assistant']
            reasoning = (m.get('reasoning_content') or '').strip()
            final = m['content'].strip()
            rows.append((i,label,digest(q),digest(reasoning) if reasoning else None,digest(final) if final else None))
    require(len(rows)==sum(shard['upstream_counts'].get(k,0) for k in (MIRO,CASCADE)) and
            checksum.hexdigest()==shard['sha256'],'retained shard mismatch')
    return shard['directory'],rows


def native_rows(path):
    if path.suffix=='.parquet':
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','response'],batch_size=256):
            yield from zip(*(col.to_pylist() for col in batch.columns))
    else:
        with path.open('rb') as f:
            for line in f:
                msgs = orjson.loads(line)['messages']
                yield msgs[0]['content'],msgs[1]['content']


def scan(arg):
    label,path,meta = arg
    require(sha(path)==meta['sha256'],'native reference changed')
    reasons,finals,both = {},{},{}
    complete = partial = 0
    for i,(q,a) in enumerate(native_rows(path)):
        trace = parts(a)
        if trace is None:
            partial += 1
            continue
        complete += 1
        q = digest(q)
        if q not in wanted[label][0]:
            continue
        reason,final = trace
        kr,kf = q+digest(reason),q+digest(final)
        if reason and kr in wanted[label][1]:
            reasons.setdefault(kr,i)
        if final and kf in wanted[label][2]:
            finals.setdefault(kf,i)
        if reason and final and kr+kf[32:] in wanted[label][3]:
            both.setdefault(kr+kf[32:],i)
    expected = meta['rows'] if label==MIRO else sum(n for _,_,n in meta['source_generator_rows'])
    require(complete+partial==expected,'native coverage mismatch')
    return reasons,finals,both,complete,partial


def main(miro,cascade):
    source = 'ultradata-query-sources.json.gz'
    native = {MIRO:('ultradata-miromind.json.gz',miro),CASCADE:('ultradata-cascade.json.gz',cascade)}
    shards = [s for s in read(source)['shards'] if any(s['upstream_counts'].get(k) for k in native)]
    with ProcessPoolExecutor(4) as pool:
        retained = dict(pool.map(accepted,shards))
    global wanted
    wanted = {label:[set() for _ in range(4)] for label in native}
    for rows in retained.values():
        for i,label,q,r,f in rows:
            qs,rs,fs,bs = wanted[label]
            qs.add(q)
            if r: rs.add(q+r)
            if f: fs.add(q+f)
            if r and f: bs.add(q+r+f)
    args = [(label,root/Path(meta['path']).name,meta) for label,(name,root) in native.items() for meta in read(name)['archive']]
    indices = {label:[{} for _ in range(3)] for label in native}
    files = []
    with ProcessPoolExecutor(3) as pool:
        for idx,(rs,fs,bs,n,partial) in enumerate(pool.map(scan,args)):
            label,path,meta = args[idx]
            files.append(dict(label=label,path=meta['path'],sha256=meta['sha256'],parsed=n,unparsed=partial))
            for store,found in zip(indices[label],(rs,fs,bs)):
                for key,i in found.items():
                    store.setdefault(key,[idx,i])
    counts = {label:Counter() for label in native}
    matches = []
    for loc,rows in retained.items():
        local = []
        for i,label,q,r,f in rows:
            rs,fs,bs = indices[label]
            refs = [rs.get(q+r) if r else None,fs.get(q+f) if f else None,bs.get(q+r+f) if r and f else None]
            counts[label]['inputs'] += 1
            counts[label]['with_reasoning'] += int(bool(r))
            for k,ref in zip(('reasoning','final','same_native_pair'),refs):
                counts[label][k] += int(ref is not None)
            if any(refs):
                local.append([i,label,refs])
        if local:
            matches.append(dict(directory=loc,matches=local))
    require(counts[MIRO]['inputs']==688326 and counts[CASCADE]['inputs']==348072,'accepted input coverage mismatch')
    dst = HERE/'ultradata-reasoning-pairs.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),native_sha256={k:sha(HERE/v[0]) for k,v in native.items()},
                                 files=files,counts=counts,matches=matches)))
    temp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
