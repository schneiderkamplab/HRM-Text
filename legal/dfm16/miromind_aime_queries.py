"""Look up native and retained MiroMind problems in the pinned historical AIME transcription."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read


def main(root,reference):
    native = 'ultradata-miromind.json.gz'
    source = read(native)
    weights = Counter(tuple(ref) for s in source['shards'] for _,_,ref in s['matches'])
    questions = defaultdict(list)
    with reference.open() as f:
        for i,row in enumerate(csv.DictReader(f)):
            questions[row['Question']].append([i,row['ID'],row['Year']])
    found = []
    counts = Counter()
    retained = Counter()
    for file_id,meta in enumerate(source['archive']):
        path = root/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'native reference changed')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question']):
            for question in batch.column(0).to_pylist():
                if question in questions:
                    refs = questions[question]
                    year = '+'.join(sorted({r[2] for r in refs}))
                    n = weights.get((file_id,i),0)
                    found.append([file_id,i,n,refs])
                    counts[year] += 1
                    retained[year] += n
                i += 1
        require(i==meta['rows'],'native rows missing')
    dst = HERE/'miromind-historical-aime.json.gz'
    with gzip.open(dst,'wb') as f:
        f.write(orjson.dumps(dict(url='https://huggingface.co/datasets/di-zhang-fdu/AIME_1983_2024/resolve/3e2cc86390666c5c756622afc0eeb9e6194496bc/AIME_Dataset_1983_2024.csv',
                    csv_sha256=sha(reference),native_sha256=sha(HERE/native),native_by_year=counts,
                    retained_by_year=retained,matches=found)))
    print(len(found),sum(retained.values()),counts.get('2024',0))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
