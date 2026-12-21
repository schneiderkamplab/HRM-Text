"""Measure the exact covering token slices for title-linked support passages."""
from bisect import bisect_left,bisect_right
from collections import Counter
import gzip
from pathlib import Path
import re
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK,HERE,load,require,sha
from miromind_query_origins import read
from wikihop_passage_titles import key


def main(catalogue):
    parent = catalogue.replace('passages.json.gz','physical-passages.json.gz')
    verified = read(parent)
    require(verified['catalogue_sha256']==sha(HERE/catalogue),'title register changed')
    keys = {h for a,b,c,docs in verified['ranges'] for h in docs}
    expressions = {}
    meta, = [s for s in load(HERE/'wikihop-source.json')['shards'] if '/train/' in s['path']]
    p = Path('/var/tmp/dfm16-wikihop/train.parquet')
    require(sha(p)==meta['sha256'],'support source changed')
    for batch in pq.ParquetFile(p).iter_batches(columns=['supports']):
        for docs in batch.column(0).to_pylist():
            for doc in docs:
                h = key(doc).hex()
                if h in keys and h not in expressions:
                    expressions[h] = re.compile(r'\s+'.join(map(re.escape,doc.split())))
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    uncertain = []
    summary = Counter()
    for a,b,c,docs in verified['ranges']:
        ids = backing[a:b].tolist()
        decoded = tok.decode(ids,skip_special_tokens=False)
        encoded = tok.encode(decoded,add_special_tokens=False)
        if encoded.ids!=ids:
            uncertain.append([a,'prompt_roundtrip'])
            continue
        begins,ends = zip(*encoded.offsets)
        require(all(x<=y for x,y in zip(begins,begins[1:])) and all(x<=y for x,y in zip(ends,ends[1:])),'unordered token offsets')
        local = []
        for h in docs:
            hits = list(expressions[h].finditer(decoded))
            require(hits,'missing previously verified document')
            for hit in hits:
                lo,hi = bisect_right(ends,hit.start()),bisect_left(begins,hit.end())
                if not expressions[h].search(tok.decode(ids[lo:hi],skip_special_tokens=False)):
                    uncertain.append([a,'slice_roundtrip',h])
                    continue
                local.append([a+lo,a+hi,h])
        if local:
            intervals = []
            for lo,hi,h in sorted(local):
                if intervals and intervals[-1][1]>=lo:
                    intervals[-1][1] = max(intervals[-1][1],hi)
                else:
                    intervals.append([lo,hi])
            summary.update(examples=1,occurrences=len(local),covering_tokens=sum(y-x for x,y in intervals))
            records.append([a,b,c,local])
    dst = HERE/catalogue.replace('passages.json.gz','passage-tokens.json.gz')
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(parent_sha256=sha(HERE/parent),backing=verified['backing'],summary=summary,ranges=records,uncertain=uncertain)))
    tmp.replace(dst)
    print(summary,len(uncertain))


if __name__=='__main__':
    main(sys.argv[1])
