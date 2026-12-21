"""Reconcile additional full-answer source matches to the previously unresolved native register."""
from collections import Counter
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read, retained_weights
from ultradata_miromind import digest


def main(root):
    base = HERE/'miromind-source-union.json'
    unresolved = HERE/'miromind-unresolved-native.json'
    residual = 'miromind-residual-pairs.json.gz'
    native = 'ultradata-miromind.json.gz'
    register = load(unresolved)
    extra = read(residual)
    require(register['union_sha256']==sha(base) and extra['initial_unresolved_sha256']==sha(unresolved),
            'incompatible intermediate registers')
    before = {tuple(ref) for ref in register['rows']}
    matched = {(f,i) for f,i,refs in extra['native_matches'] if refs}
    require(matched<=before,'new matches were previously traced')
    remaining = before-matched
    weights = retained_weights(root,native)
    native_counts = Counter()
    missing_counts = Counter()
    for f,meta in enumerate(read(native)['archive']):
        table = pq.ParquetFile(root/Path(meta['path']).name)
        i = 0
        for batch in table.iter_batches(columns=['question']):
            for question in batch.column(0).to_pylist():
                q = digest(question)
                native_counts[q] += 1
                if (f,i) in remaining:
                    missing_counts[q] += 1
                i += 1
    counts = Counter()
    for q,n in weights.items():
        missing = missing_counts[q]
        group = 'all' if missing==0 else 'none' if missing==native_counts[q] else 'some'
        counts[group] += n
    result = dict(union_sha256=sha(base),additional_sha256=sha(HERE/residual),matched=719232-len(remaining),
                  unresolved=len(remaining),remaining_rows=sorted(remaining),retained_inputs_by_native_coverage=counts)
    (HERE/'miromind-native-source-coverage.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2))
    print(result['matched'],result['unresolved'],counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
