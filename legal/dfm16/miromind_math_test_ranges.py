"""Independently verify retained MATH test prompts and map to backing intervals."""
from pathlib import Path
import gzip

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha
from miromind_query_origins import read
from ultradata_miromind import LABEL, digest


def main():
    register = read('miromind-query-origins.json.gz')['results']['hendrycks_math']
    matches = register['matches']
    if not matches:
        raise ValueError('missing benchmark evidence')
    expected = {}
    for key, (_, refs) in matches.items():
        for file_id, row, split in refs:
            if split!='test':
                continue
            meta = register['files'][file_id]
            path = DATA/'downloads/datasets/hendrycks_math'/meta['file']
            require(sha(path)==meta['sha256'],'benchmark changed')
            question = pq.read_table(path,columns=['problem']).column(0)[row].as_py()
            require(digest(question).hex()==key,'benchmark row mismatch')
            expected.setdefault(question,[]).append([meta['file'],row])
    found = locate(expected)
    require(len(found)==register['accepted_counts']['test'],'test match count differs')
    dst = HERE/'miromind-math-test-ranges.json'
    dst.write_bytes(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],ranges=found,tokens=sum(r['end']-r['start'] for r in found),
                                      register_sha256=sha(HERE/'miromind-query-origins.json.gz')),option=orjson.OPT_INDENT_2))
    print(len(found),sum(r['end']-r['start'] for r in found))


def locate(expected):
    src = read('ultradata-query-sources.json.gz')
    counts = {s['directory']:s for s in read('ultradata-target-counts.json.gz')['shards']}
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as f:
        for line in f:
            if b'UltraData-SFT-2605' in line:
                r = orjson.loads(line)
                if r['locator'] in counts:
                    bounds.setdefault(r['locator'],r['start'])
    found = []
    for s in src['shards']:
        if LABEL not in s['upstream_counts']:
            continue
        loc = s['directory']
        t = counts[loc]
        targets = np.ones(t['inputs'],dtype=np.int64)
        for pos,n in t['target_count_exceptions']:
            targets[pos] = n
        offsets = np.concatenate(([0],targets.cumsum()))
        path = Path(s['source'])
        root = next(p for p in path.parents if p.name=='input')
        directory = root.parent/'tokenized'/path.relative_to(root)
        starts,resp,lengths = [np.load(directory/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        require(sha(path)==s['sha256'] and len(starts)==offsets[-1], 'source mismatch')
        runs = iter(s['source_label_runs'])
        change = next(runs,None)
        with path.open('rb') as f:
            for i,line in enumerate(f):
                if change and change[0]==i:
                    label = change[1]
                    change = next(runs,None)
                if label!=LABEL:
                    continue
                qs = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                if len(qs)!=1 or qs[0] not in expected:
                    continue
                first,last = offsets[i:i+2]
                require(last==first+1,'unexpected target multiplicity')
                start = bounds[loc]+int(starts[first])
                end = bounds[loc]+int(resp[first])+int(lengths[first])
                found.append(dict(locator=loc,input=i,start=start,end=end,benchmark_rows=expected[qs[0]]))
    return found


if __name__=='__main__':
    main()
