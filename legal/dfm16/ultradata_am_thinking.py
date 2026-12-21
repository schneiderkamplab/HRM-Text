"""Reconcile generic AM-Thinking-labeled queries to distinct research-only and RL editions."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read

LABEL = 'AM-Thinking-v1'


def query_key(messages):
    return hashlib.sha256(orjson.dumps(messages)).digest()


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
                qs = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                require(bool(qs),'missing accepted user turn')
                rows.append([i,query_key(qs)])
    require(checksum.hexdigest()==shard['sha256'] and len(rows)==shard['upstream_counts'][LABEL],'retained rows changed')
    return shard['directory'],rows


def scan(arg):
    path,checksum = arg
    matches = {}
    i = 0
    if path.suffix=='.jsonl':
        check = hashlib.sha256()
        with path.open('rb') as f:
            for line in f:
                check.update(line)
                msgs = orjson.loads(line)['conversations']
                users = [m for m in msgs if m['from']=='human']
                key = query_key([m['value'] for m in users])
                if key in wanted:
                    sources = tuple(str((m.get('info') or {}).get('source') or '(missing)') for m in users)
                    matches.setdefault((key,sources),i)
                i += 1
        require(check.hexdigest()==checksum,'distilled archive digest mismatch')
    else:
        require(sha(path)==checksum,'RL archive digest mismatch')
        table = pq.ParquetFile(path)
        for batch in table.iter_batches(columns=['prompt','data_source']):
            for msgs,source in zip(*(col.to_pylist() for col in batch.columns)):
                key = query_key([m['content'] for m in msgs if m['role']=='user'])
                if key in wanted:
                    matches.setdefault((key,(source,)),i)
                i += 1
        require(i==table.metadata.num_rows,'RL rows missing')
    return i,matches


def main(roots):
    source = 'ultradata-query-sources.json.gz'
    retained = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(accepted,retained))
    global wanted
    wanted = {q for rows in shards.values() for i,q in rows}
    edition_file = HERE/'am-thinking-editions.json'
    entries = [(edition['repository'],root,e) for root,edition in zip(roots,load(edition_file),strict=True) for e in edition['files']]
    files = []
    maps = defaultdict(dict)
    args = [(root/Path(e['path']).name,e['sha256']) for repo,root,e in entries]
    with ProcessPoolExecutor(3) as pool:
        for f,(count,refs) in enumerate(pool.map(scan,args)):
            repo,root,e = entries[f]
            files.append(dict(repository=repo,path=e['path'],rows=count,sha256=e['sha256']))
            for (q,sources),i in refs.items():
                group = repo,e['path'],sources
                maps[q].setdefault(group,(f,i))
    groups = {}
    counts = Counter()
    evidence = []
    for loc,rows in shards.items():
        local = []
        for i,q in rows:
            refs = [[groups.setdefault(g,len(groups)),v] for g,v in sorted(maps.get(q,{}).items())]
            labels = {g[0] for g in maps.get(q,{})}
            counts['+'.join(sorted(labels)) or 'unmatched'] += 1
            local.append([i,refs])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/'ultradata-am-thinking.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(edition_file),source_sha256=sha(HERE/source),files=files,groups=list(groups),counts=counts,shards=evidence)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(list(map(Path,sys.argv[1:])))
