"""Find complete NuminaMath-CoT test problems inside retained UltraData prompts."""
from collections import defaultdict
import gzip
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_benchmark_ranges import write_ranges
from ultradata_embedded_questions import scan_sources


def main(root):
    source = 'ultradata-query-sources.json.gz'
    native = 'ultradata-numina-cot.json.gz'
    meta, = [f for f in read(native)['files'] if Path(f['path']).name.startswith('test-')]
    path = root/Path(meta['path']).name
    require(sha(path)==meta['sha256'],'NuminaMath-CoT test split changed')
    qs = pq.read_table(path,columns=['problem']).column(0).to_pylist()
    require(len(qs)==100 and all(qs),'NuminaMath-CoT test split incomplete')
    family = 'AI-MO/NuminaMath-CoT'
    refs = defaultdict(list)
    for i,q in enumerate(qs):
        refs[q].append((family,meta['path'],i))
    shards,counts = scan_sources(refs,source)
    dst = HERE/'ultradata-numina-test.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),native_sha256=sha(HERE/native),counts=counts,shards=shards)))
    temp.replace(dst)
    write_ranges(dst.name,{(family,meta['path']):qs},HERE/'ultradata-numina-test-ranges.json.gz')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
