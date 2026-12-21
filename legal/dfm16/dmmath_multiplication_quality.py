"""Recompute the target of every retained elementary DMMath multiplication prompt."""
from collections import Counter
from decimal import Decimal, Inexact, localcontext
import re

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main():
    directory = DATA / 'downloads/datasets/sapient_cleaned/data_clustered/dmmath'
    native = HERE / 'dmmath-native.json'
    number = re.compile(r'-?\d+(?:\.\d+)?')
    templates = {'Calculate N*N.', 'Multiply N and N.', 'N * N', 'N times N', 'N*N',
                 'Product of N and N.', 'What is N times N?', 'What is the product of N and N?',
                 'Work out N * N.'}
    results = []
    with localcontext() as context:
        context.prec = 100
        context.traps[Inexact] = True
        for shard in load(native)['shards']:
            if not shard['file'].endswith('__arithmetic__mul.parquet'):
                continue
            path = directory / shard['file']
            counts = Counter()
            discrepancies = []
            row = 0
            for batch in pq.ParquetFile(path).iter_batches(columns=['instruction', 'response']):
                for question, answer in zip(*(column.to_pylist() for column in batch.columns), strict=True):
                    template = number.sub('N', question)
                    require(template in templates, 'unknown multiplication prompt')
                    a, b = map(Decimal, number.findall(question))
                    require(number.fullmatch(answer), 'unexpected answer syntax')
                    if a * b != Decimal(answer):
                        discrepancies.append(row)
                    counts[template] += 1
                    row += 1
            require(row == shard['rows'], 'indexed row count mismatch')
            results.append(dict(**shard, parquet_sha256=sha(path), templates=counts, discrepancies=discrepancies))
    require(len(results) == 3, 'expected all three difficulty splits')
    (HERE / 'dmmath-multiplication-quality.json').write_bytes(orjson.dumps(
        dict(native_sha256=sha(native), shards=results), option=orjson.OPT_INDENT_2))
    print(sum(r['rows'] for r in results), sum(r['end']-r['start'] for r in results),
          sum(len(r['discrepancies']) for r in results))


if __name__ == '__main__':
    main()
