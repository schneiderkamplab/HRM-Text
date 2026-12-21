"""Check AdversarialQA development matches against full text of pinned NI instances."""
from collections import Counter
import gzip
from hashlib import sha1
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from quoref_native import norm as normalize


def main(tasks):
    with gzip.open(HERE/'adversarial-ni-origins.json.gz','rb') as f:
        origins = orjson.loads(f.read())['tasks']
    matchers = {}
    for task in tasks:
        name = task.stem.removeprefix('dfm16-')
        if not name.startswith('task1295_'):
            continue
        native = origins[name]
        raw = task.read_bytes()
        require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==native['blob'],'NI source mismatch')
        matcher = ahocorasick.Automaton()
        for row in orjson.loads(raw)['Instances']:
            if {s for s,_ in native['rows'][row['id']]['answers']} == {'dev'}:
                prompt = normalize(row['input'])
                matcher.add_word(prompt,len(prompt))
        matcher.make_automaton()
        matchers[name] = matcher
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if any(k.encode() in line for k in matchers):
                r = orjson.loads(line)
                lo, hi = bounds.get(r['locator'], (r['start'], r['start']))
                require(hi == r['start'], 'disjoint locator')
                bounds[r['locator']] = lo, r['end']
    require(len(bounds)==3, 'incomplete locators')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')
    results = {}
    ranges = []
    for loc, (base,end) in bounds.items():
        matcher, = [v for k,v in matchers.items() if k in loc]
        root = DATA/'tokenized_dfm11'/loc
        a,b,c,d = [np.load(root/(k+'.npy')) for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and end-base==c[-1]+d[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]), 'index mismatch')
        counts = Counter()
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            prompt = normalize(tok.decode(backing[base+int(lo):base+int(mid)].tolist(),skip_special_tokens=False))
            matched = next(matcher.iter(prompt),None) is not None
            if matched:
                ranges.append(dict(locator=loc,start=base+int(lo),end=base+int(hi)))
            counts.update(rows=1, matched=int(matched), tokens=int(hi-lo), matched_tokens=int(hi-lo)*matched)
        results[loc] = counts
    receipt = dict(backing=load(HERE/'inventory/receipt.json')['backing'],origins_sha256=sha(HERE/'adversarial-ni-origins.json.gz'),locators=results,ranges=ranges)
    with gzip.open(HERE/'adversarial-ni-physical-contexts.json.gz','rb') as f:
        direct = orjson.loads(f.read())
    keys = lambda records: sorted((r['locator'],r['start'],r['end']) for r in records)
    require(keys(ranges)==keys(r for r in direct['ranges'] if r['heldout']),'independent physical matches differ')
    receipt['physical_sha256'] = sha(HERE/'adversarial-ni-physical-contexts.json.gz')
    (HERE/'adversarial-ni-development-inputs.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(results)


if __name__ == '__main__':
    main(list(map(Path,sys.argv[1:])))
