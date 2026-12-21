"""Find FLAN examples whose complete stored response is only turn framing."""
from collections import Counter
import gzip

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK,DATA,HERE,load,require,sha


def main():
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'flan__' not in line:
                continue
            r = orjson.loads(line)
            loc = r['locator']
            if r['stage']!='dfm11' or not loc.startswith('flan__'):
                continue
            lo,hi = bounds.get(loc,(r['start'],r['start']))
            require(hi==r['start'],'disjoint FLAN shard')
            bounds[loc] = lo,r['end']
    require(bounds,'no FLAN shards')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    framing = [106,107]
    require(tok.decode(framing,skip_special_tokens=False)=='<turn|>\n','turn framing changed')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    counts = Counter()
    for loc,(lo,hi) in sorted(bounds.items()):
        root = DATA/'tokenized_dfm11'/loc
        a,b,c,d = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(len(a)==len(d) and a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c)
                and np.array_equal(c[:-1]+d[:-1],a[1:]),'FLAN shard boundary mismatch')
        counts.update(shards=1,examples=len(a),tokens=hi-lo)
        candidates = np.flatnonzero(d==len(framing))
        offsets = lo+c[candidates].astype(np.int64)
        selected = candidates[(backing[offsets]==framing[0]) & (backing[offsets+1]==framing[1])]
        for j in selected:
            records.append(dict(locator=loc,row=int(j),bounds=[lo+int(a[j]),lo+int(c[j]),lo+int(c[j])+2]))
    previous = load(HERE/'wikihop-empty-subject-targets.json')
    known = {(r['locator'],r['row'],tuple(r['bounds'])) for r in previous['examples']}
    require(known<={(r['locator'],r['row'],tuple(r['bounds'])) for r in records},'previously verified WikiHop targets missing')
    counts.update(empty_examples=len(records),empty_example_tokens=sum(r['bounds'][2]-r['bounds'][0] for r in records))
    dst = HERE/'flan-empty-responses.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],framing=framing,
                    wikihop_sha256=sha(HERE/'wikihop-empty-subject-targets.json'),counts=counts,examples=records)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main()
