"""Check which epoch prompt and response slices actually contain address-shaped text."""
from collections import Counter
import gzip

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from folketing_contact_check import EMAIL


def main():
    source = HERE/'folketing-native-contact-candidates.json.gz'
    native = orjson.loads(gzip.open(source).read())
    bounds = sorted((r['start'],r['end']) for r in native['ranges'])
    low,high = np.asarray(bounds,dtype=np.int64).T
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    cache = {}
    epochs = []
    for epoch in load(BACK/'validated.json')['epochs']:
        root = BACK/f"epoch_{epoch['epoch']}"
        arrays = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(all(len(a)==epoch['rows'] for a in arrays),'incomplete epoch')
        counts = Counter()
        seen = set()
        for i in range(0,epoch['rows'],1_000_000):
            examples = set()
            matched = set()
            for role,(starts,lengths) in zip(('prompt','response'),zip(arrays[::2],arrays[1::2]),strict=True):
                a = starts[i:i+1_000_000].astype(np.int64)
                b = a+lengths[i:i+1_000_000]
                pos = np.flatnonzero((a<high[-1]) & (b>low[0]) & (a<b))
                native_row = np.searchsorted(high,a[pos],side='right')
                ok = b[pos]>low[native_row]
                for j,k in zip(pos[ok],native_row[ok],strict=True):
                    lo,hi = int(a[j]),int(b[j])
                    require(low[k]<=lo<hi<=high[k],'cross-example epoch slice')
                    examples.add(int(j))
                    counts['selected_tokens']+=hi-lo
                    if (lo,hi) not in cache:
                        data = tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False).encode()
                        cache[lo,hi] = sum(len(m.group().split(b'@')[0])<=64 for m in EMAIL.finditer(data))
                    n = cache[lo,hi]
                    if n:
                        counts[role+'_matches']+=n
                        matched.add(int(j))
                        seen.add(int(k))
            counts['selected_examples']+=len(examples)
            counts['examples_with_pattern']+=len(matched)
        epochs.append(dict(epoch=epoch['epoch'],distinct_native_rows_with_pattern=len(seen),**counts))
    out = dict(backing=native['backing'],native_sha256=sha(source),validated_sha256=sha(BACK/'validated.json'),epochs=epochs)
    (HERE/'folketing-contact-epoch-text.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(epochs)


if __name__ == '__main__':
    main()
