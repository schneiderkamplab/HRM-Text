"""Measure frozen epoch selection of unresolved native retrieval intervals."""
import gzip
import json
import numpy as np
import orjson
from build import BACK, HERE, load, require, sha
from synth_passage_epochs import intersections


def main():
    receipt = HERE/'synth-unassigned-blocks-500.json'
    index = receipt.with_suffix('.jsonl.gz')
    meta = load(receipt)
    summary = HERE/'synth-catalogue-summary-500.json'
    require(sha(index)==meta['records_sha256'] and sha(summary)==meta['summary_sha256'] and meta['shards']==500,
            'unresolved evidence mismatch')
    with gzip.open(index) as f:
        bounds = [(r['start'],r['end']) for r in map(orjson.loads,f)]
    low,high = np.array(bounds,dtype=np.int64).reshape(-1,2).T
    require(len(low)==meta['blocks'] and np.all(low<high) and np.all(high[:-1]<=low[1:]) and
            int((high-low).sum())==meta['tokens'],'unresolved intervals mismatch')
    epochs = intersections(low,high) if len(low) else [
        dict(epoch=e['epoch'],distinct_passages=0) for e in load(BACK/'validated.json')['epochs']]
    print(json.dumps(dict(receipt_sha256=sha(receipt),validated_sha256=sha(BACK/'validated.json'),epochs=epochs),indent=2))


if __name__=='__main__':
    main()
