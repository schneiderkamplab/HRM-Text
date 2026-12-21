"""Locate complete held-out DuoRC inputs in frozen NI prompts, including demonstrations."""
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
    origin_file = HERE/'duorc-ni-plots.json.gz'
    origins = orjson.loads(gzip.open(origin_file).read())['tasks']
    matchers = {}
    for name, info in origins.items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI source mismatch')
        task = orjson.loads(raw)
        rows = list(task['Instances'])
        for group in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(task[group]))
        matcher = ahocorasick.Automaton()
        other = []
        for row in rows:
            text = normalize(row['input'])
            splits = {s for _,s,_,_ in info['rows'][row['id']]}
            if splits and splits <= {'dev','test'}:
                matcher.add_word(text,text)
            else:
                other.append(text)
        if not len(matcher):
            matchers[name] = None
            continue
        matcher.make_automaton()
        excluded = {key for text in other for _,key in matcher.iter(text)}
        clean = ahocorasick.Automaton()
        for key in matcher.keys():
            if key not in excluded:
                clean.add_word(key,len(key))
        clean.make_automaton()
        matchers[name] = clean
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if any(k.encode() in line for k in matchers):
                r = orjson.loads(line)
                lo, hi = bounds.get(r['locator'], (r['start'], r['start']))
                require(hi == r['start'], 'disjoint locator')
                bounds[r['locator']] = lo, r['end']
    require(all(any(name in loc for loc in bounds) for name in matchers),'missing task')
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
            matched = matcher is not None and next(matcher.iter(prompt),None) is not None
            if matched:
                ranges.append(dict(locator=loc,start=base+int(lo),end=base+int(hi)))
            counts.update(rows=1, matched=int(matched), tokens=int(hi-lo), matched_tokens=int(hi-lo)*matched)
        results[loc] = counts
    receipt = dict(backing=load(HERE/'inventory/receipt.json')['backing'],origins_sha256=sha(origin_file),locators=results,ranges=ranges)
    with (HERE/'duorc-ni-heldout-inputs.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as f:
            f.write(orjson.dumps(receipt))
    print(sum(results.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
