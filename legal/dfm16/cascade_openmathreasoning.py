"""Reconcile Cascade-labeled retained queries to the OpenMathReasoning problem-source fields."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_cascade import LABEL, accepted
from ultradata_miromind import digest


def scan(arg):
    path,checksum = arg
    require(sha(path)==checksum,'OpenMathReasoning file digest mismatch')
    p = pq.ParquetFile(path)
    hits = {}
    i = 0
    for batch in p.iter_batches(columns=['problem','problem_source'],batch_size=4096):
        for question,label in zip(*(col.to_pylist() for col in batch.columns)):
            if question:
                q = digest(question)
                if q in wanted:
                    hits.setdefault((q,label),i)
            i += 1
    require(i==p.metadata.num_rows,'OpenMathReasoning reference incomplete')
    return i,hits


def main(root):
    source = 'ultradata-query-sources.json.gz'
    native = 'ultradata-cascade.json.gz'
    native_shards = {s['directory']:s for s in read(native)['shards']}
    shards = [s for s in read(source)['shards'] if LABEL in s['upstream_counts']]
    global wanted
    wanted = Counter()
    groups = defaultdict(Counter)
    with ProcessPoolExecutor(4) as pool:
        for loc,rows in pool.map(accepted,shards):
            for (i,q,_),(j,queries,_,_) in zip(rows,native_shards[loc]['matches'],strict=True):
                require(i==j,'incompatible accepted inputs')
                wanted[q] += 1
                groups[q]['+'.join(sorted(queries)) or 'unresolved'] += 1
    entries = orjson.loads((root/'tree.json').read_bytes())
    require(len(entries)==231,'OpenMathReasoning archive incomplete')
    files = []
    matches = defaultdict(dict)
    args = [(root/Path(e['path']).name,e['lfs']['oid']) for e in entries]
    with ProcessPoolExecutor(4) as pool:
        for f,(n,hits) in enumerate(pool.map(scan,args)):
            for (q,label),row in hits.items():
                matches[q].setdefault(label or '(missing)',[f,row])
            files.append(dict(path=entries[f]['path'],sha256=args[f][1],rows=n))
    counts = defaultdict(Counter)
    for q,labels in groups.items():
        name = '+'.join(sorted(matches[q])) if q in matches else 'unmatched'
        for native_label,n in labels.items():
            counts[native_label][name] += n
    require(sum(sum(c.values()) for c in counts.values())==348072,'accepted input coverage mismatch')
    dst = HERE/'cascade-openmathreasoning.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(revision='d3d08664755704f422af97d43a7ff0ded4bd95df',files=files,native_sha256=sha(HERE/native),
              source_sha256=sha(HERE/source),counts=counts,matches={q.hex():[wanted[q],refs] for q,refs in matches.items()})))
    tmp.replace(dst)
    print({k:sum(v.values()) for k,v in counts.items()},len(matches))


if __name__=='__main__':
    main(Path(sys.argv[1]))
