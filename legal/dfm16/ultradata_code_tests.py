"""Look up held-out coding task statements in UltraData user messages without executing dataset code."""
from collections import defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from ultradata_benchmark_ranges import write_ranges
from ultradata_embedded_questions import scan_sources


def main(root):
    editions = HERE/'code-benchmark-editions.json'
    source = 'ultradata-query-sources.json.gz'
    originals = {}
    refs = defaultdict(list)
    file_counts = {}
    for meta in load(editions):
        path = root/meta['local']
        require(sha(path)==meta['sha256'],'coding benchmark digest mismatch')
        if path.suffix=='.jsonl':
            with path.open('rb') as f:
                qs = [orjson.loads(line)['question'] for line in f]
        else:
            field = 'question' if meta['repository']=='BAAI/TACO' else 'description'
            qs = pq.read_table(path,columns=[field]).column(0).to_pylist()
        originals[meta['repository'],meta['path']] = qs
        require(all(q and q.strip() for q in qs),'empty benchmark question')
        file_counts[meta['repository']] = len(qs)
        for i,q in enumerate(qs):
            refs[q].append((meta['repository'],meta['path'],i))
    require(file_counts=={'codeparrot/apps':5000,'BAAI/TACO':1000,'deepmind/code_contests':165,'open-r1/codeforces':468},
            'coding test split coverage changed')
    shards,counts = scan_sources(refs,source)
    dst = HERE/'ultradata-code-tests.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(editions),source_sha256=sha(HERE/source),file_counts=file_counts,counts=counts,shards=shards)))
    tmp.replace(dst)
    write_ranges(dst.name,originals,HERE/'ultradata-code-test-ranges.json.gz')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
