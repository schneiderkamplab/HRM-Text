"""Join verified MiroMind query references to NuminaMath and original benchmark splits."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
from ultradata_miromind import digest


def read(name):
    with gzip.open(HERE/name, 'rb') as f:
        return orjson.loads(f.read())


def retained_weights(archive, miro_name):
    native = read(miro_name)
    used = Counter(tuple(ref) for s in native['shards'] for _, _, ref in s['matches'])
    weights = Counter()
    for file_id, meta in enumerate(native['archive']):
        path = archive/Path(meta['path']).name
        require(sha(path)==meta['sha256'], 'MiroMind digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question']):
            for question in batch.column(0).to_pylist():
                n = used.get((file_id,i))
                if n:
                    weights[digest(question)] += n
                i += 1
        require(i==meta['rows'], 'MiroMind coverage mismatch')
    require(sum(weights.values())==688326, 'accepted inputs missing')
    return weights


def main(archive):
    miro_name = 'ultradata-miromind.json.gz'
    weights = retained_weights(archive, miro_name)
    numina_name = 'ultradata-numina-queries.json.gz'
    original = read(numina_name)
    datasets = dict(original['benchmarks'], numinamath_1_5=original['reference'])
    results = {}
    for name, files in datasets.items():
        matches = defaultdict(list)
        for file_id, meta in enumerate(files):
            path = DATA/'downloads/datasets'/name/meta['file']
            require(sha(path)==meta['sha256'], 'original changed')
            columns = ['question' if name=='gsm8k' else 'problem']
            if name=='numinamath_1_5':
                columns.append('source')
            i = 0
            for batch in pq.ParquetFile(path).iter_batches(columns=columns):
                for row in batch.to_pylist():
                    key = digest(row[columns[0]])
                    if key in weights:
                        label = row.get('source',path.name.split('-')[0])
                        matches[key].append((file_id,i,label))
                    i += 1
            require(i==meta['rows'], 'reference coverage mismatch')
        counts = Counter()
        for key, refs in matches.items():
            counts['+'.join(sorted({ref[2] for ref in refs}))] += weights[key]
        results[name] = dict(files=files,accepted_counts=counts,matched_distinct=len(matches),
                             matches={key.hex():[weights[key],refs] for key,refs in matches.items()})
        print(name,counts,flush=True)
    dst = HERE/'miromind-query-origins.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(miro_sha256=sha(HERE/miro_name),numina_register_sha256=sha(HERE/numina_name),
                                  distinct=len(weights),results=results)))
    temp.replace(dst)


if __name__=='__main__':
    main(Path(sys.argv[1]))
