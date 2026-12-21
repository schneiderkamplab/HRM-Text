"""Reconcile native DFM16 examples with final overlap decisions by exact candidate ID."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import orjson

from build import HERE, RELEASE, ROOT, label, load, require, sha


def main():
    source = RELEASE/'overlap/accepted-only/decisions/decisions.jsonl'
    decisions = {}
    with source.open('rb') as stream:
        for line in stream:
            key, _, verdict = orjson.loads(line)
            require(key not in decisions or decisions[key]==verdict, 'ambiguous overlap decision')
            decisions[key] = verdict
    receipt = load(HERE/'example-receipt.json')
    shards = []
    for shard in receipt['shards']:
        digest = hashlib.sha256()
        counts = Counter()
        exceptions = []
        with (ROOT/shard['source']).open('rb') as stream:
            for index,line in enumerate(stream):
                digest.update(line)
                row = orjson.loads(line)
                verdict = decisions.get(row['id'],'missing')
                counts[verdict] += 1
                if verdict != 'pass_overlap_screen':
                    exceptions.append([index,row['id'],verdict])
        require(sum(counts.values())==shard['rows'] and digest.hexdigest()==shard['sha256'],
                'native example receipt mismatch')
        shards.append(dict(directory=shard['directory'],counts=counts,exceptions=exceptions))
    print(json.dumps(dict(backing=receipt['backing'],decisions=label(source),sha256=sha(source),
                          example_receipt_sha256=sha(HERE/'example-receipt.json'),shards=shards),
                     separators=(',',':')))


if __name__ == '__main__':
    main()
