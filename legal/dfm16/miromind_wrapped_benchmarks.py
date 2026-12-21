"""Check MiroMind questions with observed answer-format instructions against benchmark originals."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest

PREFIX = 'Return your final response within \\boxed{}. '
SUFFIX = "\n\nReturn your final response as 'Final Answer: \\boxed{<answer>}', where <answer> is the number or mathematical expression of the solution."


def main(root):
    native = 'ultradata-miromind.json.gz'
    benchmark = 'ultradata-numina-queries.json.gz'
    source = read(native)
    used = Counter(tuple(ref) for s in source['shards'] for _,_,ref in s['matches'])
    originals = defaultdict(list)
    for name,metas in read(benchmark)['benchmarks'].items():
        for meta in metas:
            path = DATA/'downloads/datasets'/name/meta['file']
            require(sha(path)==meta['sha256'],'benchmark changed')
            col = 'question' if name=='gsm8k' else 'problem'
            for i,text in enumerate(pq.read_table(path,columns=[col]).column(0).to_pylist()):
                originals[text].append([name,meta['file'],i])
    found = []
    counts = Counter()
    for file_id,meta in enumerate(source['archive']):
        path = root/Path(meta['path']).name
        require(sha(path)==meta['sha256'],'MiroMind digest mismatch')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['question']):
            for question in batch.column(0).to_pylist():
                weight = used.get((file_id,i))
                if weight:
                    body = question.removeprefix(PREFIX).removesuffix(SUFFIX)
                    if body!=question:
                        counts['wrapped_inputs'] += weight
                        if body in originals:
                            found.append([file_id,i,weight,digest(question).hex(),originals[body]])
                            counts['matched_inputs'] += weight
                i += 1
        require(i==meta['rows'],'native rows missing')
    out = dict(native_sha256=sha(HERE/native),benchmark_sha256=sha(HERE/benchmark),counts=counts,matches=found)
    (HERE/'miromind-wrapped-benchmarks.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
