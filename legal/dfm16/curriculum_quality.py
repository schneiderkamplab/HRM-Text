"""Reconcile the 4096-token release selection with the local curriculum backing."""
import json
from itertools import groupby
from pathlib import Path

import numpy as np
import orjson

from build import DATA, HERE, RELEASE, load, require, sha


def main():
    prefix = DATA/'dfm16/decision_curriculum'
    manifest = RELEASE/'prior-prepared.json'
    retained = {}
    for entry in load(manifest)['reports']:
        path = Path(entry['path'])
        if not path.name.startswith('curriculum-'):
            continue
        require(sha(path)==entry['sha256'],'curriculum preparation digest mismatch')
        with path.open('rb') as stream:
            for line in stream:
                row = orjson.loads(line)
                key = row['audit']['source_record']
                require(key not in retained,'duplicate published target')
                retained[key] = row['native_tokens']
    shards = {}
    totals = [0,0]
    for path in sorted((prefix/'input/direct').glob('*.jsonl')):
        native = prefix/'tokenized/direct'/path.name
        sizes = np.load(native/'inst_len.npy') + np.load(native/'resp_len.npy')
        with path.open('rb') as src:
            for line,size in zip(src,sizes,strict=True):
                key = orjson.loads(line)['source_id']
                expected = retained.pop(key,None)
                require(expected==(int(size) if size<=4096 else None),'release selection mismatch')
        runs = []
        offset = 0
        for rejected,group in groupby(sizes,lambda n:n>4096):
            lengths = list(group)
            end = offset+int(sum(lengths))
            if rejected:
                runs.append([offset,end])
                totals[0] += len(lengths)
                totals[1] += end-offset
            offset = end
        shards[path.name] = runs
    require(not retained,'unmatched retained examples')
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],rejected_rows=totals[0],
                          rejected_tokens=totals[1],manifest_sha256=sha(manifest),shards=shards),
                     separators=(',',':')))


if __name__=='__main__':
    main()
