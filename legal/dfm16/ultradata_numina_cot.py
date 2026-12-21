"""Reconcile complete retained prompts and answer pairs to the pinned NuminaMath-CoT edition."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from miromind_wrapped_benchmarks import PREFIX, SUFFIX
from ultradata_miromind import digest


def scan(shard):
    runs = iter(shard['source_label_runs'])
    change = next(runs,None)
    checksum = hashlib.sha256()
    matches = []
    total = 0
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            if change and change[0]==i:
                label = change[1]
                change = next(runs,None)
            msgs = orjson.loads(line)['messages']
            for j,m in enumerate(msgs):
                if m['role']!='user':
                    continue
                q = m['content']
                method = 'exact'
                if q not in questions:
                    q = q.removeprefix(PREFIX).removesuffix(SUFFIX)
                    method = 'answer_format_instruction'
                if q in questions:
                    next_msg = msgs[j+1] if j+1<len(msgs) else None
                    answer = digest(next_msg['content']) if next_msg and next_msg['role']=='assistant' else None
                    refs = [[f,k,src,a==answer] for f,k,src,a in questions[q]]
                    matches.append([i,j,label,method,refs])
            total += 1
    require(total==shard['rows'] and checksum.hexdigest()==shard['sha256'],'accepted input changed')
    return dict(directory=shard['directory'],rows=total,matches=matches)


def main(root):
    entries = orjson.loads((root/'tree.json').read_bytes())
    require(len(entries)==6,'incomplete NuminaMath-CoT archive')
    global questions
    questions = defaultdict(list)
    files = []
    for f,entry in enumerate(entries):
        path = root/Path(entry['path']).name
        require(sha(path)==entry['lfs']['oid'],'upstream file changed')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['problem','source','solution'],batch_size=1024):
            for q,label,a in zip(*(col.to_pylist() for col in batch.columns)):
                questions[q].append((f,i,label,digest(a)))
                i += 1
        require(i==table.metadata.num_rows,'NuminaMath-CoT reference incomplete')
        files.append(dict(path=entry['path'],rows=i,sha256=entry['lfs']['oid']))
    source = 'ultradata-query-sources.json.gz'
    with ProcessPoolExecutor(4) as pool:
        shards = list(pool.map(scan,read(source)['shards']))
    require(len(shards)==300 and sum(s['rows'] for s in shards)==8595404,'UltraData coverage mismatch')
    counts = defaultdict(Counter)
    for s in shards:
        for i,j,label,method,refs in s['matches']:
            splits = '+'.join(sorted({Path(files[f]['path']).name.split('-')[0] for f,k,src,a in refs}))
            counts[label][splits] += 1
            if any(a for f,k,src,a in refs):
                counts[label]['answer_pair'] += 1
    dst = HERE/'ultradata-numina-cot.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(revision='9d8d210c9f6a36c8f3cd84045668c9b7800ef517',files=files,source_sha256=sha(HERE/source),counts=counts,shards=shards)))
    temp.replace(dst)
    print(dict(counts))


if __name__=='__main__':
    main(Path(sys.argv[1]))
