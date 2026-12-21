"""Look up native MiroMind math prompts and complete answers in raw SYNTHETIC-1."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from miromind_trace_sources import parts
from ultradata_miromind import digest


def trace_digest(trace):
    import hashlib
    return hashlib.sha256(orjson.dumps(trace)).digest()


def main(miro, prime):
    source = 'ultradata-miromind.json.gz'
    native = read(source)
    questions = set()
    native_pairs = defaultdict(list)
    for file_id,meta in enumerate(native['archive']):
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','response'],batch_size=256):
            for question,answer in zip(*(col.to_pylist() for col in batch.columns)):
                q = digest(question)
                questions.add(q)
                trace = parts(answer)
                if trace:
                    native_pairs[q+trace_digest(trace)].append((file_id,i,digest(answer)))
                i += 1
        require(i==meta['rows'],'native rows missing')
    entries = orjson.loads((prime/'tree.json').read_bytes())
    require(len(entries)==111,'incomplete raw SYNTHETIC-1 archive')
    files = []
    matches = {}
    match_evidence = []
    labels = Counter()
    for file_id,entry in enumerate(entries):
        path = prime/Path(entry['path']).name
        require(sha(path)==entry['lfs']['oid'],'SYNTHETIC-1 digest mismatch')
        p = pq.ParquetFile(path)
        i = 0
        for batch in p.iter_batches(columns=['task_type','source','prompt','llm_response','problem_id','response_id'],batch_size=256):
            for row in batch.to_pylist():
                if row['task_type']=='verifiable_math':
                    labels[row['source']] += 1
                    q = digest(row['prompt'])
                    if q in questions and isinstance(row['llm_response'],str):
                        a = row['llm_response']
                        trace = parts(a)
                        refs = native_pairs.get(q+trace_digest(trace),[]) if trace else []
                        if refs:
                            original = len(match_evidence)
                            match_evidence.append([file_id,i,row['source'],row['problem_id'],row['response_id']])
                            for shard,idx,full_hash in refs:
                                matches.setdefault((shard,idx),[]).append([original,full_hash==digest(a)])
                i += 1
        require(i==p.metadata.num_rows,'raw rows missing')
        files.append(dict(path=entry['path'],rows=i,sha256=entry['lfs']['oid']))
    dst = HERE/'miromind-synthetic-raw.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(revision='f08fe8ccdb5be7ea7d3645179aa0361a8ad0a37e',files=files,native_sha256=sha(HERE/source),
                     raw_math_labels=labels,source_rows=match_evidence,native_matches=[[s,i,refs] for (s,i),refs in matches.items()])))
    tmp.replace(dst)
    print(len(matches),len(match_evidence),sum(labels.values()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
