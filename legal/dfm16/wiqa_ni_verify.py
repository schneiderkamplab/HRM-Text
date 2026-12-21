"""Verify complete WIQA NI process inputs physically present in each retained prompt."""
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
    source = HERE/'wiqa-ni-processes.json'
    origins = load(source)['tasks']
    effect_file = HERE/'wiqa-ni-effects.json'
    effects = load(effect_file)
    require(effects['process_join_sha256']==sha(source),'effect evidence mismatch')
    labels = {}
    matchers = {}
    for name, info in origins.items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==info['blob'],'NI blob mismatch')
        task = orjson.loads(raw)
        rows = list(task['Instances'])
        for kind in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{kind}/{i}') for i,r in enumerate(task[kind]))
        matcher = ahocorasick.Automaton()
        for row in rows:
            require({split for split,_ in info['instances'][row['id']]}=={'train'},'unknown process split')
            prompt = normalize(row['input'])
            matcher.add_word(prompt,len(prompt))
            if name.startswith('task1727_') and row['id'].startswith('task1727-'):
                evidence = effects['rows'][row['id']]
                labels.setdefault(prompt,set()).update(r[3] for r in evidence['publisher'])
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
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            prompt = normalize(tok.decode(backing[base+int(lo):base+int(mid)].tolist(),skip_special_tokens=False))
            hits = {(pos+1-size,pos+1) for pos,size in matcher.iter(prompt)}
            if '__task1727_' in loc:
                require(hits,'missing WIQA input')
                lo_char,hi_char = max(hits,key=lambda hit:(hit[1],-hit[0]))
                remainder = prompt[hi_char:]
                require(len(remainder)<100 and '<turn|>' in remainder,'trailing WIQA query unverified')
                candidates = labels[prompt[lo_char:hi_char]]
                answer = tok.decode(backing[base+int(mid):base+int(hi)].tolist(),skip_special_tokens=False).removesuffix('<turn|>\n').strip()
                if answer.startswith('Output: '):
                    counts['output_prefix'] += 1
                    answer = answer.removeprefix('Output: ')
                if answer.startswith('Solution: '):
                    counts['solution_prefix'] += 1
                    answer = answer.removeprefix('Solution: ')
                if answer.endswith('\n****'):
                    counts['separator_suffix'] += 1
                    answer = answer.removesuffix('\n****')
                require(answer in candidates,'physical answer differs from publisher')
                counts['publisher_label_agrees'] += 1
                counts['publisher_labels_conflict'] += int(len(candidates)>1)
            counts.update(rows=1, matched=int(bool(hits)), occurrences=len(hits), tokens=int(hi-lo), matched_tokens=int(hi-lo)*bool(hits))
        results[loc] = counts
    receipt = dict(backing=load(HERE/'inventory/receipt.json')['backing'],origins_sha256=sha(source),effects_sha256=sha(effect_file),locators=results)
    (HERE/'wiqa-ni-process-inputs.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(sum(results.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
