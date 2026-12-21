"""Verify completed passage files and total their physical exposure by source and license."""
from collections import Counter
import gzip
import json
from urllib.parse import urlsplit

import orjson

from build import HERE, load, require, sha


def main():
    backing = load(HERE/'backing.json')['digest']
    totals = Counter()
    labels = Counter()
    hosts = Counter()
    sources = set()
    shards = {}
    last = 0
    for path in sorted(HERE.glob('synth-[0-9][0-9][0-9]-passages.json')):
        receipt = load(path)
        index = path.with_suffix('.jsonl.gz')
        base = path.name.removesuffix('-passages.json')
        source = load(HERE/(base+'.json'))
        require(receipt['backing']==backing and receipt['source_sha256']==source['records_sha256'] and
                receipt['records_sha256']==sha(index),'passage receipt mismatch')
        count = tokens = 0
        with gzip.open(index) as f:
            for row in map(orjson.loads,f):
                start,end = row['start'],row['end']
                require(last<=start<end,'unordered physical passage intervals')
                last = end
                count+=1
                tokens+=end-start
                sources.add(row['source'])
                hosts[urlsplit(row['source'] or '').hostname or '(missing host)']+=1
                labels[row['seed_license']]+=1
        require(count==receipt['counts']['located'] and tokens==receipt['counts']['covering_tokens'],
                'passage totals mismatch')
        totals.update(receipt['counts'])
        shards[base] = sha(path)
    print(json.dumps(dict(backing=backing,shards_verified=len(shards),counts=totals,source_urls=len(sources),
                          source_hosts=hosts,seed_labels=labels,shard_receipts=shards),indent=2))


if __name__=='__main__':
    main()
