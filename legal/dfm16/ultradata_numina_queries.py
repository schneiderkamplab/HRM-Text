"""Compare retained NuminaMath-labeled queries to pinned originals and benchmark splits."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path
import re

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha


MATH = re.compile(r'\$\$(.+?)\$\$|(?<!\\)\$([^$\n]+?)(?<!\\)\$|\\\[(.+?)\\\]|\\\((.+?)\\\)', re.S)
LABEL = 'NuminaMath-1.5'


def digest(value):
    return hashlib.sha256(value.encode()).digest()


def equations(text):
    blocks = []
    for match in MATH.finditer(text):
        value = ''.join(next(v for v in match.groups() if v is not None).split())
        if value and value!=r'\boxed{}':
            blocks.append(value)
    if len(blocks)>=2 and sum(map(len,blocks))>=40:
        return hashlib.sha256(orjson.dumps(blocks)).digest()
    return None


def index(root, paths, question_col, source_col=None):
    exact = defaultdict(list)
    signatures = defaultdict(list)
    files = []
    for path in paths:
        name = path.relative_to(root).as_posix()
        rev,oid = (root/'.cache/huggingface/download'/(name+'.metadata')).read_text().splitlines()[:2]
        require(len(oid)==64 and sha(path)==oid,'reference digest mismatch')
        table = pq.ParquetFile(path)
        key = len(files)
        files.append(dict(file=name,revision=rev,sha256=oid,rows=table.metadata.num_rows))
        row = 0
        for batch in table.iter_batches(columns=[question_col]+([source_col] if source_col else []),batch_size=4096):
            problems = batch.column(0).to_pylist()
            labels = batch.column(1).to_pylist() if source_col else [path.name.split('-')[0]]*len(problems)
            for problem,label in zip(problems,labels):
                ref = (key,row,label)
                exact[digest(problem)].append(ref)
                signature = equations(problem)
                if signature:
                    signatures[signature].append(ref)
                row += 1
        require(row==table.metadata.num_rows,'reference row count mismatch')
    return files,exact,signatures


def compare(shard):
    runs = shard['source_label_runs']
    counts = Counter()
    found = []
    run = 0
    data_hash = hashlib.sha256()
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            data_hash.update(line)
            if run+1<len(runs) and runs[run+1][0]==i:
                run += 1
            if runs[run][1]!=LABEL:
                continue
            row = orjson.loads(line)
            q, = [m['content'] for m in row['messages'] if m['role']=='user']
            # Some translations append a separate instruction paragraph.
            body = q.rsplit('\n\n',1)[0]
            direct = originals.get(digest(q),[])
            prefix = originals.get(digest(body),[]) if body!=q else []
            sig = equations(q)
            candidates = math_blocks.get(sig,[]) if sig else []
            category = ('exact' if direct else 'complete_original_before_final_paragraph' if prefix
                        else 'unique_equations' if len(candidates)==1 else 'ambiguous_equations' if candidates
                        else 'unmatched')
            counts[category] += 1
            exact_bench = [(name,refs) for name,db in benchmarks.items() if (refs:=db.get(digest(q)))]
            if direct or prefix or candidates or exact_bench:
                found.append([i,category,direct or prefix or candidates,exact_bench])
    require(data_hash.hexdigest()==shard['sha256'] and sum(counts.values())==shard['upstream_counts'].get(LABEL,0),
            'retained shard mismatch')
    return dict(directory=shard['directory'],counts=counts,matches=found)


if __name__=='__main__':
    root = DATA/'downloads/datasets'
    numina = root/'numinamath_1_5'
    files,originals,math_blocks = index(numina,sorted(numina.glob('data/*.parquet')),'problem','source')
    require(len(files)==3 and sum(f['rows'] for f in files)==896215,'Numina reference coverage changed')
    benchmarks = {}
    bench_files = {}
    for name,pattern,col in [('gsm8k','main/*.parquet','question'),('hendrycks_math','*/*.parquet','problem')]:
        folder = root/name
        bench_files[name],benchmarks[name],_ = index(folder,sorted(folder.glob(pattern)),col)
    src = HERE/'ultradata-query-sources.json.gz'
    with gzip.open(src,'rb') as f:
        shards = [s for s in orjson.loads(f.read())['shards'] if LABEL in s['upstream_counts']]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(compare,shards))
    counts = Counter()
    for r in results:
        counts.update(r['counts'])
    require(sum(counts.values())==519677,'Numina retained inputs incomplete')
    out = dict(query_source_sha256=sha(src),reference=files,benchmarks=bench_files,counts=counts,shards=results)
    dst = HERE/'ultradata-numina-queries.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(out,option=orjson.OPT_SORT_KEYS))
    temp.replace(dst)
    print(counts)
