"""Translate publisher-confirmed UltraData query labels to original physical spans."""
from collections import Counter
import gzip

import numpy as np
import orjson

from build import HERE, load, require, sha
from pathlib import Path


def main():
    source_file = HERE/'ultradata-query-sources.json.gz'
    target_file = HERE/'ultradata-target-counts.json.gz'
    with gzip.open(source_file,'rb') as f:
        source = orjson.loads(f.read())
    with gzip.open(target_file,'rb') as f:
        targets = orjson.loads(f.read())
    require(source['reservoir_sha256']==targets['reservoir_sha256'],'different source registries')
    mapped = {s['directory']:s for s in targets['shards']}
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'UltraData-SFT-2605' in line:
                r = orjson.loads(line)
                if r['locator'] in mapped:
                    start,previous = bounds.get(r['locator'],(r['start'],r['start']))
                    require(previous==r['start'],'disjoint physical shard')
                    bounds[r['locator']] = start,r['end']
    require(mapped.keys()==bounds.keys()=={s['directory'] for s in source['shards']},'shard sets differ')
    rows = []
    summary = {}
    for s in source['shards']:
        locator = s['directory']
        t = mapped[locator]
        lo,hi = bounds[locator]
        require(t['inputs']==s['rows'] and t['source_sha256']==s['sha256']
                and not t['rendered_length_mismatches'],'source row reconciliation failed')
        counts = np.ones(t['inputs'],dtype=np.int64)
        for pos,n in t['target_count_exceptions']:
            counts[pos] = n
        offsets = np.concatenate(([0],counts.cumsum()))
        require(offsets[-1]==t['targets'] and hi-lo==t['original_tokens'],'physical size mismatch')
        # Original indices include omitted targets whose tokens are still in the backing.
        entry = Path(s['source'])
        input_dir = next(p for p in entry.parents if p.name=='input')
        original = input_dir.parent/'tokenized'/entry.relative_to(input_dir)
        a,b,c,d = [np.load(original/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(len(a)==t['targets'] and a[0]==0 and c[-1]+d[-1]==hi-lo
                and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'original indices changed')
        token_offsets = np.concatenate((a.astype(np.int64),[hi-lo]))
        omitted = np.asarray(t['omitted_target_indices'],dtype=np.int64)
        runs = s['source_label_runs']
        require(runs and runs[0][0]==0,'invalid initial label run')
        for (start,label),(end,_) in zip(runs,runs[1:]+[[s['rows'],None]]):
            require(start<end,'non-increasing label runs')
            first,last = offsets[[start,end]]
            u,v = token_offsets[[first,last]]
            missed = omitted[omitted.searchsorted(first):omitted.searchsorted(last)]
            key = label or '(unmatched query)'
            cnt = summary.setdefault(key,Counter())
            cnt.update(inputs=end-start,targets=int(last-first),tokens=int(v-u),omitted_targets=len(missed),
                       omitted_tokens=int((b[missed]+d[missed]).sum()))
            if v>u:
                rows.append([lo+int(u),lo+int(v),label])
    require(sum(v['tokens'] for v in summary.values())==8947949742
            and sum(v['omitted_tokens'] for v in summary.values())==510227,'inventory totals changed')
    result = dict(backing=load(HERE/'inventory/receipt.json')['backing'],query_sha256=sha(source_file),
                  counts_sha256=sha(target_file),summary=summary,ranges=sorted(rows))
    dst = HERE/'ultradata-source-ranges.json.gz'
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(result,option=orjson.OPT_SORT_KEYS))
    temp.replace(dst)
    print(len(summary),len(rows))


if __name__=='__main__':
    main()
