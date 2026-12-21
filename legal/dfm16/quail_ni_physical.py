"""Verify retained QuAIL NI prompts against passages from source-linked tasks."""
from collections import Counter
import gzip
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from quail_ni_origins import normalize


def main(tasks):
    origins = load(HERE/'quail-ni-origins.json')
    matchers = {}
    for task in tasks:
        native = origins[task.name.removeprefix('dfm16-')]
        require(sha(task) == native['sha256'], 'NI task mismatch')
        matcher = ahocorasick.Automaton()
        for row in load(task)['Instances']:
            require(native['rows'][row['id']], 'unknown source')
            prompt = normalize(row['input'])
            matcher.add_word(prompt, len(prompt))
        matcher.make_automaton()
        matchers[task.stem.removeprefix('dfm16-')] = matcher
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'task886_quail' in line or b'task887_quail' in line:
                r = orjson.loads(line)
                lo, hi = bounds.get(r['locator'], (r['start'], r['start']))
                require(hi == r['start'], 'disjoint locator')
                bounds[r['locator']] = lo, r['end']
    require(len(bounds)==6, 'incomplete locators')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')
    results = {}
    for loc, (base,end) in bounds.items():
        matcher, = [v for k,v in matchers.items() if k in loc]
        root = DATA/'tokenized_dfm11'/loc
        a,b,c,d = [np.load(root/(k+'.npy')) for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and end-base==c[-1]+d[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]), 'index mismatch')
        counts = Counter()
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            prompt = normalize(tok.decode(backing[base+int(lo):base+int(mid)].tolist(),skip_special_tokens=False))
            matched = next(matcher.iter(prompt),None) is not None
            counts.update(rows=1, matched=int(matched), tokens=int(hi-lo), matched_tokens=int(hi-lo)*matched)
        results[loc] = counts
    receipt = dict(backing=load(HERE/'inventory/receipt.json')['backing'],origins_sha256=sha(HERE/'quail-ni-origins.json'),locators=results)
    (HERE/'quail-ni-physical.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(results)


if __name__ == '__main__':
    main(list(map(Path,sys.argv[1:])))
