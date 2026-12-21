"""Reconcile pending Cascade math query sources against six publisher JSONL files."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest

LABEL = 'Nemotron-Cascade-SFT-Stage-1/math'
REVISION = 'e59a356b107737562f064ec252e6adacbc737899'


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
            if label==LABEL:
                msgs = orjson.loads(line)['messages']
                qs = [m['content'] for m in msgs if m['role']=='user']
                answers = [m['content'] for m in msgs if m['role']=='assistant']
                require(len(qs)==len(answers)==1,'unexpected retained conversation shape')
                rows.append((i,digest(qs[0]),digest(answers[0])))
    require(len(rows)==shard['upstream_counts'][LABEL] and checksum.hexdigest()==shard['sha256'],'input changed')
    return shard['directory'],rows


def scan(args):
    path,expected = args
    queries,full,final = {},{},{}
    counts = Counter()
    checksum = hashlib.sha256()
    with path.open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            row = orjson.loads(line)
            msgs = row['messages']
            require(row['category']=='math' and [m['role'] for m in msgs]==['user','assistant'],'unexpected Cascade conversation')
            source = row['source']
            counts[source,row['generator']] += 1
            q = digest(msgs[0]['content'])
            if q in wanted_queries:
                queries.setdefault((q,source),i)
                a = msgs[1]['content']
                k = q+digest(a)
                if k in wanted_pairs:
                    full.setdefault((k,source),i)
                if a.startswith('<think>') and a.count('</think>')==1:
                    k = q+digest(a.partition('</think>')[2].strip())
                    if k in wanted_pairs:
                        final.setdefault((k,source),i)
    require(checksum.hexdigest()==expected,'Cascade file digest mismatch')
    return queries,full,final,counts


def main(root):
    source = 'ultradata-query-sources.json.gz'
    retained = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(accepted,retained))
    global wanted_queries,wanted_pairs
    wanted_queries = {q for rows in shards.values() for _,q,_ in rows}
    wanted_pairs = {q+a for rows in shards.values() for _,q,a in rows}
    entries = orjson.loads((root/'tree.json').read_bytes())
    reference = HERE/'ultradata-cascade-reference.json'
    pinned = orjson.loads(reference.read_bytes())
    require(pinned['revision']==REVISION and [(e['path'],e['lfs']['oid'],e['size']) for e in entries]==
            [(e['path'],e['sha256'],e['bytes']) for e in pinned['files']] and len(entries)==6,'Cascade edition mismatch')
    args = [(root/Path(e['path']).name,e['lfs']['oid']) for e in entries]
    maps = [defaultdict(dict) for _ in range(3)]
    archive = []
    with ProcessPoolExecutor(3) as pool:
        for f,(queries,full,final,counts) in enumerate(pool.map(scan,args)):
            for out,found in zip(maps,(queries,full,final)):
                for (k,label),i in found.items():
                    out[k].setdefault(label,(f,i))
            archive.append(dict(path=entries[f]['path'],sha256=args[f][1],source_generator_rows=[[*k,n] for k,n in counts.items()]))
    results = []
    totals = Counter()
    groups = Counter()
    for locator,rows in shards.items():
        matches = []
        for i,q,a in rows:
            qr,fr,ar = maps[0].get(q,{}),maps[1].get(q+a,{}),maps[2].get(q+a,{})
            totals['full_pair' if fr else 'final_answer_pair' if ar else 'question_only' if qr else 'unmatched'] += 1
            groups['+'.join(sorted(qr)) or 'unmatched'] += 1
            matches.append([i,qr,fr,ar])
        results.append(dict(directory=locator,matches=matches))
    require(sum(totals.values())==348072 and sum(n for e in archive for _,_,n in e['source_generator_rows'])==2668741,'coverage changed')
    dst = HERE/'ultradata-cascade.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(revision=REVISION,reference_sha256=sha(reference),source_sha256=sha(HERE/source),archive=archive,counts=totals,source_counts=groups,shards=results)))
    temp.replace(dst)
    print(totals,groups)


if __name__=='__main__':
    main(Path(sys.argv[1]))
