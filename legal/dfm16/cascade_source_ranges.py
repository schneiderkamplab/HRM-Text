"""Map independently confirmed Cascade query-source labels to actual backing intervals."""
from collections import Counter
import gzip
from pathlib import Path

import numpy as np
import orjson

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_cascade import LABEL
from ultradata_target_counts import read_indices


def main():
    name = 'ultradata-cascade.json.gz'
    native = read(name)
    inputs = [(s['directory'],[(i,'+'.join(sorted(refs))) for i,refs,_,_ in s['matches']]) for s in native['shards']]
    ranges,total,omitted = locate_inputs(inputs)
    target_file = 'ultradata-target-counts.json.gz'
    source_ranges = 'ultradata-source-ranges.json.gz'
    spans = [(a,b) for a,b,label in read(source_ranges)['ranges'] if label==LABEL]
    def merge(rows):
        result = []
        for a,b in sorted(rows):
            if result and result[-1][1]==a:
                result[-1][1] = b
            else:
                result.append([a,b])
        return result
    require(merge(spans)==merge([(a,b) for a,b,_ in ranges]),'physical label coverage changed')
    compact = []
    for a,b,group in sorted(ranges):
        if compact and compact[-1][1:]==[a,group]:
            compact[-1][1] = b
        else:
            compact.append([a,b,group])
    dst = HERE/'cascade-source-ranges.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/name),
                                  parent_sha256=sha(HERE/source_ranges),targets_sha256=sha(HERE/target_file),
                                  tokens=total,omitted_tokens=omitted,ranges=compact)))
    tmp.replace(dst)
    print(total,omitted,len(compact))


def locate_inputs(inputs_by_shard):
    registry = load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']
    entries = {s['directory']:s for s in registry}
    target_file = 'ultradata-target-counts.json.gz'
    counts = {s['directory']:s for s in read(target_file)['shards']}
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as f:
        for line in f:
            if b'UltraData-SFT-2605' in line:
                r = orjson.loads(line)
                if r['locator'] in entries:
                    bounds.setdefault(r['locator'],r['start'])
    total,omitted = Counter(),Counter()
    ranges = []
    for loc,inputs in inputs_by_shard:
        entry,t = entries[loc],counts[loc]
        require(sha(Path(entry['source']))==t['source_sha256'],'retained shard changed')
        nums = np.ones(t['inputs'],dtype=np.int64)
        for pos,n in t['target_count_exceptions']:
            nums[pos] = n
        offsets = np.concatenate(([0],nums.cumsum()))
        a,b,c,d = read_indices(Path(entry['original']))
        require(len(a)==offsets[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        skipped = set(t['omitted_target_indices'])
        for i,group in inputs:
            lo,hi = offsets[i:i+2]
            require(hi==lo+1 and group,'target coverage changed')
            start,end = bounds[loc]+int(a[lo]),bounds[loc]+int(c[lo])+int(d[lo])
            total[group] += end-start
            if lo in skipped:
                omitted[group] += end-start
            ranges.append([start,end,group])
    return ranges,total,omitted


if __name__=='__main__':
    main()
