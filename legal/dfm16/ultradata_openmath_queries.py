"""Look up retained UltraData OpenMathInstruct-2 queries in the source training split."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
from ultradata_query_sources import query_digest


SOURCE = DATA/'downloads/datasets/openmathinstruct2'
LABEL = 'OpenMathInstruct-2'


def upstream(path):
    meta = SOURCE/'.cache/huggingface/download'/('data/'+path.name+'.metadata')
    rev, oid = meta.read_text().splitlines()[:2]
    require(len(oid)==64 and sha(path)==oid,'OpenMath original shard differs from metadata')
    table = pq.ParquetFile(path)
    seen = {}
    counts = Counter()
    index = 0
    for batch in table.iter_batches(columns=['problem','problem_source'],batch_size=8192):
        for question,label in zip(*(col.to_pylist() for col in batch.columns)):
            digest = hashlib.sha256(orjson.dumps([question])).digest()
            key = digest,label
            if key not in seen:
                seen[key] = index
            counts[label] += 1
            index += 1
    require(sum(counts.values())==table.metadata.num_rows,'upstream row count mismatch')
    return path.name,rev,oid,counts,seen


def accepted(shard):
    runs = shard['source_label_runs']
    run = 0
    counts = Counter()
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            if run+1<len(runs) and i==runs[run+1][0]:
                run += 1
            if runs[run][1]!=LABEL:
                continue
            digest = bytes.fromhex(query_digest(orjson.loads(line)))
            counts[digest] += 1
    require(sum(counts.values())==shard['upstream_counts'].get(LABEL,0),'accepted source label count changed')
    return counts


def main():
    src = HERE/'ultradata-query-sources.json.gz'
    with gzip.open(src,'rb') as f:
        shards = orjson.loads(f.read())['shards']
    with ProcessPoolExecutor(8) as pool:
        wanted = Counter()
        for result in pool.map(accepted,shards):
            wanted.update(result)
    files = sorted((SOURCE/'data').glob('train-*.parquet'))
    require(len(files)==32,'full train split not available')
    matches = defaultdict(dict)
    references = {}
    with ProcessPoolExecutor(4) as pool:
        for name,rev,oid,counts,seen in pool.map(upstream,files):
            references[name] = dict(revision=rev,sha256=oid,rows_by_problem_source=counts)
            for (digest,label),i in seen.items():
                if digest in wanted:
                    matches[digest].setdefault(label,[name,i])
    groups = Counter()
    for digest,n in wanted.items():
        labels = sorted(matches.get(digest,{}))
        groups['+'.join(labels) if labels else '(unmatched)'] += n
    result = dict(ultradata_sha256=sha(src),method='Exact ordered user-message list matches single upstream problem string. First verified file and row per problem-source label.',
                  upstream=references,distinct_queries=len(wanted),matched_distinct=len(matches),
                  accepted_counts=groups,query_matches={k.hex():v for k,v in matches.items()})
    path = HERE/'ultradata-openmath-queries.json.gz'
    temp = path.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(result,option=orjson.OPT_SORT_KEYS))
    temp.replace(path)
    print(groups)


if __name__=='__main__':
    main()
