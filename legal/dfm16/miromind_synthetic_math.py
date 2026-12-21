"""Reconcile retained MiroMind prompts against Prime Intellect's math task inputs."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read, retained_weights
from ultradata_miromind import digest


def main(miro, prime):
    source = 'ultradata-miromind.json.gz'
    openr1 = 'miromind-openr1.json.gz'
    weights = retained_weights(miro,source)
    known = {bytes.fromhex(k) for k in read(openr1)['first_query_refs']}
    entries = orjson.loads((prime/'tree.json').read_bytes())
    require(len(entries)==3,'incomplete math task repository')
    matches = defaultdict(list)
    archive = []
    for file_id,entry in enumerate(entries):
        path = prime/Path(entry['path']).name
        require(sha(path)==entry['lfs']['oid'],'task shard digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['prompt','problem_id','source']):
            for prompt,problem_id,label in zip(*(col.to_pylist() for col in batch.columns)):
                q = digest(prompt)
                if q in weights:
                    matches[q].append((file_id,i,problem_id,label))
                i += 1
        require(i==table.metadata.num_rows,'task shard coverage mismatch')
        archive.append(dict(path=entry['path'],rows=i,sha256=entry['lfs']['oid']))
    counts,distinct = Counter(),Counter()
    for q,n in weights.items():
        labels = []
        if q in known:
            labels.append('OpenR1')
        if q in matches:
            labels.append('PrimeIntellect')
        group = '+'.join(labels) or 'neither'
        counts[group] += n
        distinct[group] += 1
    dst = HERE/'miromind-synthetic-math.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(revision='2ad7c92aaa5efa5a4a8c74e43d57b432529f339b',archive=archive,
            retained_sha256=sha(HERE/source),openr1_sha256=sha(HERE/openr1),counts=counts,distinct=distinct,
            matches={q.hex():[weights[q],refs] for q,refs in matches.items()})))
    tmp.replace(dst)
    print(counts,distinct)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
