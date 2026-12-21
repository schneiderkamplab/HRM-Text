"""Find exact OpenR1 generation pairs in the MiroMind source archive."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def main(miro, openr1):
    source = 'ultradata-miromind.json.gz'
    native = read(source)
    used = Counter(tuple(ref) for s in native['shards'] for _,_,ref in s['matches'])
    reference = orjson.loads((openr1/'tree.json').read_bytes())
    require(len(reference)==20,'incomplete OpenR1 train split')
    queries = {}
    pairs = {}
    archive = []
    for file_id,entry in enumerate(reference):
        path = openr1/Path(entry['path']).name
        require(sha(path)==entry['lfs']['oid'],'OpenR1 digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['problem','source','generations'],batch_size=256):
            for row in batch.to_pylist():
                q = digest(row['problem'])
                queries.setdefault(q,(file_id,i,row['source']))
                for j,answer in enumerate(row['generations']):
                    if isinstance(answer,str):
                        pairs.setdefault(q+digest(answer),(file_id,i,j,row['source']))
                i += 1
        require(i==table.metadata.num_rows,'OpenR1 coverage mismatch')
        archive.append(dict(path=entry['path'],sha256=entry['lfs']['oid'],rows=i))
    groups = defaultdict(Counter)
    weights = Counter()
    native_rows = []
    for file_id,meta in enumerate(native['archive']):
        path = miro/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        table = pq.ParquetFile(path)
        i = 0
        for batch in table.iter_batches(columns=['question','response'],batch_size=512):
            for row in batch.to_pylist():
                q = digest(row['question'])
                weights[q] += used.get((file_id,i),0)
                hit = pairs.get(q+digest(row['response']))
                if hit:
                    groups[q]['exact_native_pair'] += 1
                    native_rows.append([file_id,i,hit])
                elif q in queries:
                    groups[q]['question_only'] += 1
                i += 1
        require(i==meta['rows'],'MiroMind coverage mismatch')
    accepted = Counter()
    for q,n in weights.items():
        key = '+'.join(sorted(groups.get(q,{}))) or 'unmatched'
        accepted[key] += n
    require(sum(accepted.values())==688326,'retained query counts changed')
    dst = HERE/'miromind-openr1.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(openr1_revision='e4e141ec9dea9f8326f4d347be56105859b2bd68',
             miro_sha256=sha(HERE/source),archive=archive,native_pairs=native_rows,
             retained_query_groups=accepted,first_query_refs={q.hex():queries[q] for q,n in weights.items() if n and q in queries})))
    tmp.replace(dst)
    print(len(native_rows),accepted)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
