"""Enumerate distinct seed texts for all native records matching retained rStar questions."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest


def main(root):
    parent = 'ultradata-rstar.json.gz'
    native = read(parent)
    weights = Counter()
    for shard in native['shards']:
        for _,_,refs,_ in shard['matches']:
            require(len(refs)==1 and refs[0][0]=='synthetic_sft','unexpected native subset')
            f,i,_ = refs[0][2]
            weights[f,i] += 1
    all_seeds = defaultdict(dict)
    witness = {}
    for f,m in enumerate(native['files']):
        if not m['path'].startswith('synthetic_sft/'):
            continue
        path = root/m['path']
        require(sha(path)==m['sha256'],'native edition changed')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question','seed_question','seed_source'],batch_size=2048):
            for q,seed,platform in zip(*(col.to_pylist() for col in batch.columns),strict=True):
                key = digest(q)
                seed_key = (platform,digest(seed) if seed else None)
                all_seeds[key].setdefault(seed_key,[f,i])
                if (f,i) in weights:
                    witness[f,i] = key
                i += 1
        require(i==m['rows'],'native rows missing')
    require(witness.keys()==weights.keys(),'unresolved native witness')
    alternatives = []
    counts = Counter()
    missing = 0
    for (f,i),q in witness.items():
        seeds = all_seeds[q]
        counts[len(seeds)] += weights[f,i]
        if any(key[1] is None for key in seeds):
            missing += weights[f,i]
        if len(seeds)>1:
            alternatives.append([f,i,weights[f,i],list(seeds.values())])
    dst = HERE/'rstar-seed-alternatives.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(parent_sha256=sha(HERE/parent),counts={str(k):v for k,v in counts.items()},
                                       missing_seed_inputs=missing,alternatives=alternatives)))
    tmp.replace(dst)
    print(counts,missing)


if __name__=='__main__':
    main(Path(sys.argv[1]))
