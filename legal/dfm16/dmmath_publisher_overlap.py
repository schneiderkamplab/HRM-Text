"""Measure exact publisher evaluation question and answer reuse in verified DMMath training shards."""
import base64
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import file_digest
import multiprocessing
from pathlib import Path
import sys
import tarfile

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def scan(shard):
    source = DATA/'downloads/datasets/sapient_cleaned/data_clustered/dmmath'/shard['file']
    rows = []
    counts = Counter()
    offset = 0
    for batch in pq.ParquetFile(source).iter_batches(columns=['instruction','response']):
        for q,a in zip(*(column.to_pylist() for column in batch.columns),strict=True):
            group = questions.get(q)
            if group is not None:
                exact = a in group
                counts['matching_questions'] += 1
                counts['matching_pairs'] += exact
                rows.append((offset,exact))
            offset += 1
    require(offset==shard['rows'],'unexpected source length')
    return dict(file=shard['file'],rows=offset,counts=counts,matches=rows)


def main(archive):
    global questions
    meta = load(HERE/'dmmath-archive.json')
    with archive.open('rb') as f:
        require(archive.stat().st_size==meta['size'] and base64.b64encode(file_digest(f,'md5').digest()).decode()==meta['md5_base64'],'publisher archive mismatch')
    questions = defaultdict(set)
    sources = {}
    with tarfile.open(archive,mode='r|gz') as tf:
        for member in tf:
            path = Path(member.name)
            if member.isfile() and path.parent.name in ('interpolate','extrapolate') and path.suffix=='.txt':
                lines = tf.extractfile(member).read().decode().splitlines()
                require(len(lines)%2==0,'unpaired evaluation line')
                for q,a in zip(lines[::2],lines[1::2],strict=True):
                    questions[q].add(a)
                sources[member.name] = len(lines)//2
    require(set(sources)=={s for s in meta['files'] if Path(s).parent.name in ('interpolate','extrapolate') and s.endswith('.txt')},'evaluation scope differs')
    native = load(HERE/'dmmath-native.json')
    with ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('fork')) as pool:
        result = list(pool.map(scan,native['shards']))
    totals = sum((Counter(r['counts']) for r in result),Counter())
    out = dict(backing=native['backing'],native_sha256=sha(HERE/'dmmath-native.json'),archive_receipt_sha256=sha(HERE/'dmmath-archive.json'),
               source_comparison_sha256=sha(HERE/'dmmath-row-check.json'),evaluation_files=sources,distinct_questions=len(questions),
               totals=totals,shards=result)
    (HERE/'dmmath-publisher-overlap.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(totals)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
