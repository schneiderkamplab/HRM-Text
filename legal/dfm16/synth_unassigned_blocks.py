"""Subtract attributed retrieval intervals from native blocks and preserve unresolved locations."""
import gzip
import json
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha


def main(summary_path, output):
    summary = load(summary_path)
    count = tokens = 0
    temp = output.with_suffix('.partial')
    with temp.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for stem, hashes in summary['receipts'].items():
            assigned = set()
            for kind, expected in zip(('cross-sources','listed-candidates'),hashes,strict=True):
                path = HERE/'synth-full-catalogue'/(stem+'-'+kind+'.json')
                index = path.with_suffix('.jsonl.gz')
                require(sha(path)==expected and sha(index)==load(path)['records_sha256'],'attribution changed')
                with gzip.open(index) as stream:
                    for row in map(orjson.loads,stream):
                        key = (row['start'],row['end'],row['block'],row['upstream_row'])
                        require(key not in assigned,'duplicate assignment')
                        assigned.add(key)
            native = HERE/(stem+'-retrieval.jsonl.gz')
            require(sha(native)==load(HERE/(stem+'-retrieval.json'))['records_sha256'],'native index changed')
            with gzip.open(native) as stream:
                for row in map(orjson.loads,stream):
                    for block,lo,hi in row['blocks']:
                        key = (lo,hi,block,row['upstream_row'])
                        if key in assigned:
                            assigned.remove(key)
                            continue
                        writer.write(orjson.dumps(dict(shard=stem,native_row=row['native_row'],upstream_row=row['upstream_row'],
                                                       block=block,start=lo,end=hi))+b'\n')
                        count+=1
                        tokens+=hi-lo
            require(not assigned,'assignment absent from native index')
    require(count==summary['totals']['unresolved'] and tokens==summary['totals']['unresolved_tokens'],
            'unresolved coverage mismatch')
    temp.replace(output)
    print(json.dumps(dict(summary_sha256=sha(summary_path),records_sha256=sha(output),shards=summary['shards'],
                          blocks=count,tokens=tokens),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
