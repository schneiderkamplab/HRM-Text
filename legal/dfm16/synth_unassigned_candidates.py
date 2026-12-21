"""Recover all full-text candidate credits for unresolved native retrieval intervals."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import sqlite3
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from synth_retrieval_sources import digest


def main(cache, database, output):
    index = HERE/'synth-unassigned-blocks-500.jsonl.gz'
    meta = load(HERE/'synth-unassigned-blocks-500.json')
    require(sha(index) == meta['records_sha256'], 'unassigned index changed')
    wanted = defaultdict(lambda: defaultdict(list))
    with gzip.open(index) as stream:
        for row in map(orjson.loads, stream):
            wanted[row['shard']][row['upstream_row']].append(row)
    manifest = load(HERE/'synth-publisher-manifest.json')['files']
    counts = Counter()
    temp = output.with_suffix('.partial')
    with sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True) as db, temp.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        db.execute('BEGIN')
        require({f'synth_{n:03d}.parquet':s for n,s in db.execute('SELECT shard, sha FROM shards')} == manifest, 'catalogue mismatch')
        for stem, rows in sorted(wanted.items()):
            name = stem.replace('-', '_')+'.parquet'
            path = cache/name
            if name == 'synth_001.parquet' and not path.exists():
                path = Path('/var/tmp/dfm16-pleias-synth-001.parquet')
            require(sha(path) == manifest[name], 'publisher snapshot changed')
            offset = 0
            for batch in pq.ParquetFile(path).iter_batches(batch_size=2048,columns=['constraints','query_seed_url','additional_seed_url']):
                for i in range(offset,offset+len(batch)):
                    if i not in rows:
                        continue
                    source = batch.slice(i-offset,1).to_pylist()[0]
                    docs = {int(m[1]):digest(m[2]) for m in re.finditer(r'<source_(\d+)>\s*(.*?)\s*</source_\1>',source['constraints'],re.S) if m[2]}
                    listed = set((source['additional_seed_url'] or '').splitlines()) | {source['query_seed_url']}
                    for row in rows.pop(i):
                        key = docs[row['block']]
                        matches = [dict(url=u,license=l,listed=u in listed) for u,l in db.execute('SELECT DISTINCT url,license FROM seeds WHERE digest=? ORDER BY url,license',(key,))]
                        n = sum(m['listed'] for m in matches)
                        require(matches and n != 1, 'resolved block in unresolved set')
                        counts['multiple_listed' if n else 'none_listed'] += 1
                        counts['tokens'] += row['end']-row['start']
                        writer.write(orjson.dumps(dict(**row,source_text_sha256=key.hex(),candidates=matches))+b'\n')
                offset += len(batch)
            require(not rows, 'missing upstream rows')
    require(counts['multiple_listed']+counts['none_listed'] == meta['blocks'] and counts['tokens']==meta['tokens'], 'incomplete replay')
    temp.replace(output)
    print(json.dumps(dict(unassigned_sha256=sha(index),records_sha256=sha(output),counts=counts),indent=2))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
