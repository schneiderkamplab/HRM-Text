"""Find complete benchmark test questions in every accepted UltraData user turn."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
from miromind_query_origins import read
from miromind_wrapped_benchmarks import PREFIX, SUFFIX


def compare(shard):
    checksum = hashlib.sha256()
    matches = []
    counts = Counter()
    runs = iter(shard['source_label_runs'])
    change = next(runs,None)
    total = 0
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            if change and change[0]==i:
                label = change[1]
                change = next(runs,None)
            hits = []
            for j,m in enumerate(orjson.loads(line)['messages']):
                if m['role']!='user':
                    continue
                q = m['content']
                if q in problems:
                    hits.append((j,'exact',problems[q]))
                else:
                    body = q.removeprefix(PREFIX).removesuffix(SUFFIX)
                    if body!=q and body in problems:
                        hits.append((j,'answer_format_instruction',problems[body]))
            if hits:
                matches.append((i,label,hits))
                counts[label] += 1
            total += 1
    require(checksum.hexdigest()==shard['sha256'] and total==shard['rows'],'accepted shard mismatch')
    return dict(directory=shard['directory'],rows=total,matches=matches,counts=counts)


if __name__=='__main__':
    source = 'ultradata-query-sources.json.gz'
    benchmark = 'ultradata-numina-queries.json.gz'
    refs = read(benchmark)['benchmarks']
    problems = defaultdict(list)
    for name,metas in refs.items():
        for meta in metas:
            path = DATA/'downloads/datasets'/name/meta['file']
            if not path.name.startswith('test-'):
                continue
            require(sha(path)==meta['sha256'],'benchmark changed')
            col = 'question' if name=='gsm8k' else 'problem'
            for i,text in enumerate(pq.read_table(path,columns=[col]).column(0).to_pylist()):
                problems[text].append((name,meta['file'],i))
    shards = read(source)['shards']
    with ProcessPoolExecutor(5) as pool:
        results = list(pool.map(compare,shards))
    counts = Counter()
    for r in results:
        counts.update(r['counts'])
    require(len(results)==300 and sum(r['rows'] for r in results)==8595404,'UltraData coverage mismatch')
    dst = HERE/'ultradata-benchmark-questions.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),benchmark_sha256=sha(HERE/benchmark),counts=counts,shards=results)))
    tmp.replace(dst)
    print(counts)
