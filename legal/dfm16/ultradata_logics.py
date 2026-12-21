"""Verify retained Logics math prompts, subsources and response fields against the publisher archive."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson

from build import HERE, load, require, sha
from miromind_query_origins import read
from miromind_trace_sources import parts
from ultradata_miromind import digest

LABEL = 'Logics-STEM-SFT-Dataset-Open-1.6M/math'


def accepted(shard, target_label=LABEL):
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
            if label==target_label:
                msgs = orjson.loads(line)['messages']
                q, = [m['content'] for m in msgs if m['role']=='user']
                a, = [m for m in msgs if m['role']=='assistant']
                r = (a.get('reasoning_content') or '').strip()
                rows.append((i,digest(q),digest(r) if r else None,digest(a['content'].strip())))
    require(len(rows)==shard['upstream_counts'][target_label] and checksum.hexdigest()==shard['sha256'],'input changed')
    return shard['directory'],rows


def scan(arg):
    path,checksum = arg
    check = hashlib.sha256()
    queries = {}
    reasons,finals,both = {},{},{}
    subjects = Counter()
    with path.open('rb') as f:
        for i,line in enumerate(f):
            check.update(line)
            row = orjson.loads(line)
            subjects[row.get('subject') or '(missing)'] += 1
            q = digest(row['question'])
            if q in wanted[0]:
                group = tuple(row.get(k) or '(missing)' for k in ('dataset','subset','source','subject'))
                queries.setdefault((q,group),i)
                trace = parts(row['response']) if isinstance(row.get('response'),str) else None
                if trace:
                    r,a = (digest(s) for s in trace)
                    if q+r in wanted[1]: reasons.setdefault(q+r,i)
                    if q+a in wanted[2]: finals.setdefault(q+a,i)
                    if q+r+a in wanted[3]: both.setdefault(q+r+a,i)
    require(check.hexdigest()==checksum,'Logics publisher digest mismatch')
    return queries,reasons,finals,both,subjects


def main(root):
    source = 'ultradata-query-sources.json.gz'
    retained = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(accepted,retained))
    global wanted
    wanted = [set() for _ in range(4)]
    for rows in shards.values():
        for i,q,r,a in rows:
            wanted[0].add(q)
            wanted[2].add(q+a)
            if r:
                wanted[1].add(q+r)
                wanted[3].add(q+r+a)
    ref = HERE/'ultradata-logics-reference.json'
    entries = load(ref)['files']
    require(len(entries)==10,'incomplete Logics edition')
    args = [(root/Path(e['path']).name,e['sha256']) for e in entries]
    qr = defaultdict(dict)
    maps = [{},{},{}]
    archive = []
    group_ids = {}
    with ProcessPoolExecutor(4) as pool:
        for f,(queries,reason,final,both,subjects) in enumerate(pool.map(scan,args)):
            for (q,group),i in queries.items():
                group_id = group_ids.setdefault(group,len(group_ids))
                qr[q].setdefault(group_id,[f,i])
            for output,found in zip(maps,(reason,final,both)):
                for key,i in found.items():
                    output.setdefault(key,[f,i])
            archive.append(dict(path=entries[f]['path'],sha256=args[f][1],subjects=subjects))
    counts = Counter()
    results = []
    for loc,rows in shards.items():
        local = []
        for i,q,r,a in rows:
            groups = sorted(qr.get(q,{}).items())
            refs = [maps[0].get(q+r) if r else None,maps[1].get(q+a),maps[2].get(q+r+a) if r else None]
            counts['inputs'] += 1
            counts['question'] += bool(groups)
            counts['with_reasoning'] += bool(r)
            for field,hit in zip(('reasoning','final','both'),refs):
                counts[field] += hit is not None
            local.append([i,groups,refs])
        results.append(dict(directory=loc,matches=local))
    dst = HERE/'ultradata-logics.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),reference_sha256=sha(ref),files=archive,
                                  groups=list(group_ids),counts=counts,shards=results)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
