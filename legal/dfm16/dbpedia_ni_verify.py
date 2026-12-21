"""Verify complete DBpedia NI inputs physically present in each retained prompt."""
from collections import Counter, defaultdict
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
    source = HERE/'dbpedia-ni-sources.json.gz'
    origins = orjson.loads(gzip.open(source).read())['tasks']
    matchers = {}
    credits = {}
    for name, info in origins.items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==info['blob'],'NI blob mismatch')
        task = orjson.loads(raw)
        rows = list(task['Instances'])
        for kind in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{kind}/{i}') for i,r in enumerate(task[kind]))
        matcher = ahocorasick.Automaton()
        ids = defaultdict(list)
        for row in rows:
            require({r[0] for r in info['rows'][row['id']]}=={'train'},'unknown process split')
            prompt = normalize(row['input'])
            ids[prompt].append(row['id'])
        for prompt,keys in ids.items():
            matcher.add_word(prompt,(len(prompt),tuple(sorted(keys))))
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
    require(all(any(name in loc for loc in bounds) for name in matchers), 'missing task')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')
    results = {}
    for loc, (base,end) in bounds.items():
        matcher, = [v for k,v in matchers.items() if k in loc]
        root = DATA/'tokenized_dfm11'/loc
        a,b,c,d = [np.load(root/(k+'.npy')) for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and end-base==c[-1]+d[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]), 'index mismatch')
        counts = Counter()
        ranges = []
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            prompt = normalize(tok.decode(backing[base+int(lo):base+int(mid)].tolist(),skip_special_tokens=False))
            hits = [(pos+1-size,pos+1,keys) for pos,(size,keys) in matcher.iter(prompt)]
            require(hits,'missing complete NI input')
            last = max(hits,key=lambda hit:(hit[1],-hit[0]))
            counts['active_near_end'] += int(len(prompt)-last[1]<100)
            ranges.append([base+int(lo),base+int(mid),base+int(hi),hits])
            counts.update(rows=1, matched=int(bool(hits)), occurrences=len(hits), tokens=int(hi-lo), matched_tokens=int(hi-lo)*bool(hits))
        results[loc] = counts
        credits[loc] = ranges
    receipt = dict(backing=load(HERE/'inventory/receipt.json')['backing'],origins_sha256=sha(source),locators=results)
    hit_file = HERE/'dbpedia-ni-input-origins.json.gz'
    with hit_file.open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(dict(backing=receipt['backing'],source_sha256=sha(source),locators=credits)))
    receipt['hits_sha256'] = sha(hit_file)
    (HERE/'dbpedia-ni-physical-inputs.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(sum(results.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
