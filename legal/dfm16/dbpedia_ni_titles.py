"""Resolve titles presented alongside NI task 630 abstracts in both publisher splits."""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import gzip
import re
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha


def main(publisher, path):
    source = HERE/'dbpedia-ni-sources.json.gz'
    origins = orjson.loads(gzip.open(source).read())
    info = origins['tasks'][path.stem]
    raw = path.read_bytes()
    require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI mismatch')
    task = orjson.loads(raw)
    rows = list(task['Instances'])
    for group in ('Positive Examples','Negative Examples'):
        rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(task[group]))
    titles = {}
    needed = defaultdict(list)
    for row in rows:
        _,title = re.split(r'\n\s*Title:\s*',row['input'],maxsplit=1,flags=re.I)
        titles[row['id']] = title.strip()
        needed[title.strip()]
    for shard in origins['shards']:
        path = publisher/shard['url'].split('/')[-1]
        require(sha(path)==shard['sha256'],'publisher mismatch')
        split = path.name.split('-')[0]
        offset = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['title']):
            for title in batch.column(0).to_pylist():
                if title.strip() in needed:
                    needed[title.strip()].append((split,offset))
                offset += 1
        require(offset==shard['rows'],'split incomplete')
    results = {}
    counts = Counter()
    for row in rows:
        key = row['id']
        title = titles[key]
        refs = needed[title]
        same = any(r[2].strip()==title for r in info['rows'][key])
        answer = row['output'] if isinstance(row['output'],str) else row['output'][0]
        results[key] = dict(title=title,title_refs=refs,matches_abstract_title=same,answer=answer)
        counts['+'.join(sorted({s for s,_ in refs})) or 'unresolved'] += 1
        counts['same_title' if same else 'different_title'] += 1
        if key.startswith('task') and (answer.lower()=='yes')!=same:
            counts['instance_label_differs'] += 1
    result = dict(source_sha256=sha(source),counts=counts,rows=results)
    (HERE/'dbpedia-ni-titles.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
