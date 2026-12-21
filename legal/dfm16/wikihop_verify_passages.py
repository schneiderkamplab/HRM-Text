"""Independently verify title-linked token slices against the original WikiHop passages."""
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer
import pyarrow.parquet as pq
import orjson

from build import BACK,HERE,load,require,sha
from miromind_query_origins import read
from wikihop_passage_titles import key


def main(catalogue):
    parent = catalogue.replace('passages.json.gz','physical-passages.json.gz')
    slices = catalogue.replace('passages.json.gz','passage-tokens.json.gz')
    doc = read(slices)
    physical = read(parent)
    titles = read(catalogue)
    require(doc['parent_sha256']==sha(HERE/parent) and physical['catalogue_sha256']==sha(HERE/catalogue),'stale references')
    source = Path('/var/tmp/dfm16-wikihop/train.parquet')
    meta, = [s for s in load(HERE/'wikihop-source.json')['shards'] if '/train/' in s['path']]
    require(sha(source)==meta['sha256'],'source changed')
    texts = {}
    for batch in pq.ParquetFile(source).iter_batches(columns=['supports'],batch_size=1024):
        for passages in batch.column(0).to_pylist():
            for passage in passages:
                h = key(passage).hex()
                if h in titles['matches']:
                    texts[h] = ' '.join(passage.split())
    expected = {(a,b,c):set(hs) for a,b,c,hs in physical['ranges']}
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    def contains(a,b,h):
        return texts[h] in ' '.join(tok.decode(backing[a:b].tolist(),skip_special_tokens=False).split())
    covered = []
    observed = {}
    n = 0
    nonminimal = []
    for a,b,c,hits in doc['ranges']:
        observed[a,b,c] = {h for lo,hi,h in hits}
        for lo,hi,h in hits:
            require(a<=lo<hi<=b and contains(lo,hi,h),'invalid physical passage witness')
            if contains(lo+1,hi,h) or contains(lo,hi-1,h):
                nonminimal.append([lo,hi,h])
            covered.append((lo,hi))
            n += 1
    union = 0
    end = 0
    for lo,hi in sorted(covered):
        union += max(hi-max(lo,end),0)
        end = max(end,hi)
    require(union==doc['summary']['covering_tokens'] and n==doc['summary']['occurrences'],'physical totals mismatch')
    missing = sum(len(hs-observed.get(k,set())) for k,hs in expected.items())
    for k,hs in observed.items():
        require(hs<=expected[k],'slice outside verified physical register')
    result = dict(slices_sha256=sha(HERE/slices),examples=len(observed),occurrences=n,union_tokens=union,
                  distinct_passages=len({h for hs in observed.values() for h in hs}),missing_example_passages=missing,
                  nonminimal_slices=nonminimal)
    out = HERE/catalogue.replace('passages.json.gz','passage-verification.json')
    out.write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(len(nonminimal),missing,union)


if __name__=='__main__':
    main(sys.argv[1])
