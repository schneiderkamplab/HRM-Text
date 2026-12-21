"""Reconcile DBpedia NI abstract text with all publisher splits, titles and categories."""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import gzip
import re
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha


def main(publisher,tasks):
    pins = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    inputs = {}
    repaired = {}
    needed = defaultdict(list)
    for n in range(629,634):
        path, = tasks.glob(f'task{n}_*.json')
        raw = path.read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pins[path.stem],'NI mismatch')
        task = orjson.loads(raw)
        rows = list(task['Instances'])
        for group in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(task[group]))
        inputs[path.stem] = {}
        for r in rows:
            text = re.split(r'\n\s*(?:Title|Question|Options):',r['input'],maxsplit=1,flags=re.I)[0].strip()
            text = re.sub(r'^(?:Text|Context):\s*','',text,flags=re.I)
            key = ' '.join(text.split())
            if "√©" in key:
                decoded = key.encode("mac_roman").decode("utf-8")
                require(decoded.encode("utf-8").decode("mac_roman")==key,"encoding round trip failed")
                repaired[path.stem,r["id"]] = decoded
                needed[decoded]
            needed[key]
            inputs[path.stem][r['id']] = key
    files = load(HERE/'dbpedia14-source.json')['shards']
    for info in files:
        path = publisher/info['url'].split('/')[-1]
        require(sha(path)==info['sha256'],'publisher mismatch')
        split = path.name.split('-')[0]
        offset = 0
        for batch in pq.ParquetFile(path).iter_batches(batch_size=8192):
            for r in batch.to_pylist():
                key = ' '.join(r['content'].split())
                if key in needed:
                    needed[key].append((split,offset,r['title'],r['label']))
                offset += 1
        require(offset==info['rows'],'split incomplete')
    result = {}
    for task,ids in inputs.items():
        rows = {k:needed[v] for k,v in ids.items()}
        recovered = {}
        for (name,k),text in repaired.items():
            if name==task and not rows[k] and needed[text]:
                rows[k] = needed[text]
                recovered[k] = "UTF-8 decoded as MacRoman"
        counts = Counter('+'.join(sorted({ref[0] for ref in values})) or 'unresolved' for values in rows.values())
        result[task] = dict(blob=pins[task],rows=rows,counts=counts,encoding_recovered=recovered)
        print(task,counts)
    with (HERE/'dbpedia-ni-sources.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(dict(shards=files,tasks=result)))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
