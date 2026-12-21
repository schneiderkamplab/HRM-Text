"""Recover verified retained matches from documented MiroMind prompt wrappers."""
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha
from miromind_math_test_ranges import locate
from miromind_query_origins import read
from miromind_wrapped_benchmarks import PREFIX, SUFFIX
from ultradata_miromind import digest


def main():
    register = HERE/'miromind-wrapped-benchmarks.json'
    source = load(register)
    metas = {m['file']:m for m in read('ultradata-numina-queries.json.gz')['benchmarks']['hendrycks_math']}
    expected = {}
    total = 0
    for _,_,weight,key,refs in source['matches']:
        hits = [(name,row) for dataset,name,row in refs if dataset=='hendrycks_math' and Path(name).name.startswith('test-')]
        if hits:
            total += weight
        for name,row in hits:
            path = DATA/'downloads/datasets/hendrycks_math'/name
            require(sha(path)==metas[name]['sha256'],'benchmark changed')
            q = pq.read_table(path,columns=['problem']).column(0)[row].as_py()
            candidates = [s for s in (PREFIX+q,q+SUFFIX,PREFIX+q+SUFFIX) if digest(s).hex()==key]
            require(len(candidates)==1,'full original and exact formatting instruction required')
            expected.setdefault(candidates[0],[]).append([name,row])
    found = locate(expected)
    require(len(found)==total,'retained and native joins disagree')
    dst = HERE/'miromind-wrapped-test-ranges.json'
    result = dict(backing=load(HERE/'inventory/receipt.json')['backing'],register_sha256=sha(register),
                  ranges=found,tokens=sum(r['end']-r['start'] for r in found))
    dst.write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2))
    print(len(found),result['tokens'])


if __name__=='__main__':
    main()
