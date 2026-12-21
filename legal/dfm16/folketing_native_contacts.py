"""Scan the frozen parliamentary examples for residual address patterns without recording their text."""
from collections import Counter
from pathlib import Path
import gzip

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from folketing_contact_check import EMAIL


def main():
    locators = {}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if b'folketing' in line:
            row = orjson.loads(line)
            loc = row['locator']
            base,end = locators.get(loc,(row['start'],row['start']))
            require(row['start']==end,'fragmented parliamentary locator')
            locators[loc] = base,row['end']
    require(len(locators)==16,'locator set changed')
    tokenizer = Path(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    decoder = load(tokenizer)['decoder']
    require(decoder=={'type':'Sequence','decoders':[{'type':'Replace','pattern':{'String':'▁'},'content':' '},{'type':'ByteFallback'},{'type':'Fuse'}]},'decoder semantics changed')
    tok = Tokenizer.from_file(str(tokenizer))
    vocab = tok.get_vocab()
    anchors = np.zeros(max(vocab.values())+1,dtype=bool)
    for symbol,index in vocab.items():
        anchors[index] = '@' in symbol or symbol.lower()=='<0x40>'
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summaries = {}
    for loc,(base,end) in locators.items():
        root = DATA/'tokenized_dfm11'/loc
        start,mid,resp = [np.load(root/(key+'.npy')) for key in ('inst_start','resp_start','resp_len')]
        require(start[0]==0 and end-base==mid[-1]+resp[-1] and np.array_equal(start[1:],mid[:-1]+resp[:-1]),'native boundaries differ')
        hits = set()
        for lo in range(base,end,4_000_000):
            positions = np.flatnonzero(anchors[backing[lo:min(lo+4_000_000,end)]])+lo-base
            hits.update((np.searchsorted(start,positions,side='right')-1).tolist())
        counts = Counter(examples=len(start),tokens=end-base,examples_with_at_token=len(hits))
        for i in sorted(hits):
            lo,hi = base+int(start[i]),base+int(mid[i]+resp[i])
            text = tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False).encode()
            matches = [list(m.span()) for m in EMAIL.finditer(text) if len(m.group().split(b'@')[0])<=64]
            if matches:
                records.append(dict(locator=loc,row=i,start=lo,end=hi,byte_spans=matches))
                counts.update(matched_examples=1,matches=len(matches),whole_example_tokens=hi-lo)
        summaries[loc] = counts
        print(loc,counts,flush=True)
    receipt = dict(backing=load(HERE/'backing.json')['digest'],tokenizer_sha256=sha(tokenizer),at_token_ids=np.flatnonzero(anchors).tolist(),summaries=summaries,ranges=records)
    with (HERE/'folketing-native-contact-candidates.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))


if __name__ == '__main__':
    main()
