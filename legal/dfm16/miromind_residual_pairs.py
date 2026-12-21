"""Find complete native question/answer pairs without requiring parsable thinking tags."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import ijson
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def main(miro, prime, light):
    register = HERE/'miromind-unresolved-native.json'
    unresolved = load(register)
    by_file = defaultdict(set)
    for f,i in unresolved['rows']:
        by_file[f].add(i)
    wanted = defaultdict(list)
    queries = set()
    for f,indices in by_file.items():
        meta = read_native[f]
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'native reference changed')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','response'],batch_size=512):
            for q,a in zip(*(col.to_pylist() for col in batch.columns)):
                if i in indices:
                    queries.add(q)
                    wanted[q,digest(a)].append([f,i])
                i += 1
    require(sum(map(len,wanted.values()))==len(unresolved['rows']),'native input missing')
    rows = []
    matches = defaultdict(list)
    def compare(q,a,label,p,i):
        if q in queries and isinstance(a,str):
            native_rows = wanted.get((q,digest(a)))
            if native_rows:
                idx = len(rows)
                rows.append([label,p,i])
                for f,j in native_rows:
                    matches[f,j].append(idx)
    raw_name = 'miromind-synthetic-raw.json.gz'
    for m in read(raw_name)['files']:
        path = prime/Path(m['path']).name
        require(sha(path)==m['sha256'],'raw reference changed')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['task_type','prompt','llm_response'],batch_size=512):
            for kind,q,a in zip(*(col.to_pylist() for col in batch.columns)):
                if kind=='verifiable_math':
                    compare(q,a,'SYNTHETIC-1',m['path'],i)
                i += 1
        require(i==m['rows'],'raw shard incomplete')
    trace_name = 'miromind-trace-sources.json.gz'
    for m in read(trace_name)['files']:
        if m['label']=='Light-R1':
            path = light/Path(m['path']).name
            require(sha(path)==m['sha256'],'Light-R1 reference changed')
            with path.open('rb') as f:
                for i,row in enumerate(ijson.items(f,'item')):
                    msgs = row['conversations']
                    if [msg['from'] for msg in msgs]==['user','assistant']:
                        compare(msgs[0]['value'],msgs[1]['value'],'Light-R1',m['path'],i)
    dst = HERE/'miromind-residual-pairs.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(initial_unresolved_sha256=sha(register),source_sha256={k:sha(HERE/k) for k in (raw_name,trace_name)},
             initial_native_rows=unresolved['rows'],source_rows=rows,native_matches=[[f,i,v] for (f,i),v in matches.items()])))
    tmp.replace(dst)
    print(len(matches),Counter(r[0] for r in rows))


if __name__=='__main__':
    read_native = read('ultradata-miromind.json.gz')['archive']
    main(*map(Path,sys.argv[1:]))
