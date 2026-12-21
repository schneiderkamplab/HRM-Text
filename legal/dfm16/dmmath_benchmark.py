"""Find release benchmark prompt matches in every stored DeepMind Mathematics shard."""
import hashlib
import json
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq

from build import DATA, HERE, ROOT, load, require, sha

sys.path.insert(0,str(ROOT))
from scripts.decontaminate_mimir_grounded_500k_exact import ANSWER_CONTRACT, OPTION_LINE, instruction_units

BENCH = DATA/'dfm14/release-v1/benchmark-hashes.json'
ASCII = str.maketrans({n: ' ' if unicodedata.category(chr(n))[0] in 'PSZ' else chr(n).casefold()
                       for n in range(128)})


def initialize():
    global hashes
    hashes = {bytes.fromhex(h) for h in load(BENCH)['hashes']}


def scan(shard):
    source = DATA/'downloads/datasets/sapient_cleaned/data_clustered/dmmath'/shard['file']
    hits = []
    offset = 0
    for batch in pq.ParquetFile(source).iter_batches(columns=['instruction'],batch_size=8192):
        for text in batch.column(0).to_pylist():
            if text.isascii() and not OPTION_LINE.search(text) and not ANSWER_CONTRACT.search(text):
                value = ' '.join(text.translate(ASCII).split())
                units = (value,) if value else ()
            else:
                units = instruction_units(text)
            if any(hashlib.sha256(unit.encode()).digest() in hashes for unit in units):
                hits.append(offset)
            offset += 1
    require(offset==shard['rows'],'unexpected row count')
    return dict(file=shard['file'],rows=offset,matched_rows=hits)


if __name__ == '__main__':
    native = load(HERE/'dmmath-native.json')
    with ProcessPoolExecutor(max_workers=8,initializer=initialize) as pool:
        shards=list(pool.map(scan,native['shards']))
    print(json.dumps(dict(backing=native['backing'],benchmark_sha256=sha(BENCH),shards=shards),indent=2))
