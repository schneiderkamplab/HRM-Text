"""Reconcile the first-wave DFM16 sampler length gate to physical backing offsets."""
import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from build import BACK, DATA, HERE, ROOT, load, require, sha


def main(output):
    output.mkdir(exist_ok=True,parents=True)
    stage = DATA/'sampled_dfm16'
    limit = load(stage/'metadata.json')['max_seq_len']
    expected = load(stage/'additions.json')
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        extents = defaultdict(list)
        for row in map(json.loads,stream):
            if row['stage']=='dfm16':
                extents[row['locator']].append((row['start'],row['end']))
    groups = defaultdict(list)
    for locator, spans in extents.items():
        path = ROOT/locator
        root = next(p.parent for p in path.parents if p.name=='tokenized')
        groups[root].append((path,spans))
    require(len(groups)==len(expected),'source count mismatch')
    prepared = load(DATA/'dfm16/decisions-v1/preparation_summary.json')['sources'] + [load(DATA/'dfm16/hetionet/prepared.json')]
    sources = {Path(r['tokenized_path']).resolve().parent:r for r in prepared}
    reports,excluded = [],[]
    for (root,shards),record in zip(groups.items(),expected,strict=True):
        source = sources[root.resolve()]
        require(source['repo_id']==record['repo_id'],'source identity mismatch')
        eligible_rows = eligible_tokens = excluded_rows = excluded_tokens = 0
        for path, spans in shards:
            start,lens,target,response = [np.load(path/(k+'.npy'),mmap_mode='r')
                                          for k in ('inst_start','inst_len','resp_start','resp_len')]
            require(all(x[1]==y[0] for x,y in zip(spans,spans[1:])),'noncontiguous backing mapping')
            base,end = spans[0][0],spans[-1][1]
            require(start[0]==0 and np.array_equal(start+lens,target) and
                    np.array_equal(target[:-1]+response[:-1],start[1:]) and
                    target[-1]+response[-1]==end-base,'unindexed native payload')
            total = lens+response
            bad = (total>limit)|(response==0)
            eligible_rows += int((~bad).sum())
            eligible_tokens += int(total[~bad].sum())
            excluded_rows += int(bad.sum())
            excluded_tokens += int(total[bad].sum())
            begins = np.flatnonzero(bad & ~np.r_[False,bad[:-1]])
            ends = np.flatnonzero(bad & ~np.r_[bad[1:],False])
            excluded.append(np.column_stack((base+start[begins],base+target[ends]+response[ends])))
        require((eligible_rows,eligible_tokens,excluded_rows)==tuple(record[k] for k in
                ('eligible_rows','eligible_tokens','excluded_rows')),'sampler reconciliation mismatch')
        reports.append(dict(repo=record['repo_id'],eligible_rows=eligible_rows,eligible_tokens=eligible_tokens,
                            excluded_rows=excluded_rows,excluded_tokens=excluded_tokens))
    filename = output/'addition-length-ranges.npy'
    np.save(filename,np.concatenate(excluded).astype('<u8'))
    (output/'addition-lengths.json').write_text(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],
        limit=limit,additions_sha256=sha(stage/'additions.json'),ranges_sha256=sha(filename),
        sources=reports),indent=2)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    main(parser.parse_args().output)
