"""Look up full source question text across all pinned original coding competition splits."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from ultradata_embedded_questions import scan_sources


def original_questions(root,meta):
    path = root/meta['local']
    require(sha(path)==meta['sha256'],'coding reference changed')
    if path.suffix=='.jsonl':
        with path.open('rb') as f:
            return [orjson.loads(line)['question'] for line in f]
    field = 'question' if meta['repository']=='BAAI/TACO' else 'description'
    return pq.read_table(path,columns=[field]).column(0).to_pylist()


def main(root):
    source = 'ultradata-query-sources.json.gz'
    editions = HERE/'code-original-editions.json'
    refs = defaultdict(list)
    files = []
    for meta in load(editions):
        qs = original_questions(root,meta)
        split = Path(meta['path']).stem.partition('-')[0]
        missing = 0
        nonlexical = []
        for i,q in enumerate(qs):
            if not q or not q.strip():
                missing += 1
            elif not any(c.isalnum() for c in q):
                nonlexical.append(i)
            else:
                refs[q].append((meta['repository'],meta['path'],i))
        files.append(dict(**meta,split=split,rows=len(qs),missing=missing,nonlexical=nonlexical))
    shards,counts = scan_sources(refs,source)
    by_split = defaultdict(Counter)
    for s in shards:
        for i,label,hits in s['matches']:
            splits = sorted({Path(path).stem.partition('-')[0] for _,_,rows in hits for repo,path,n in rows})
            by_split[label]['+'.join(splits)] += 1
    dst = HERE/'ultradata-code-origins.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(editions),source_sha256=sha(HERE/source),files=files,counts=counts,split_counts=by_split,shards=shards)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
