"""Independently verify claimed NI spans using publisher plots and native boundaries."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    files = load(HERE/'duorc-split-check.json')['publisher_files']
    stems = defaultdict(set)
    for name,digest in files.items():
        path = archive/name
        require(sha(path)==digest,'publisher mismatch')
        split = path.stem.split('_')[1]
        for row in orjson.loads(path.read_bytes()):
            plot = ''.join(row['plot'].split())
            if plot:
                stems[plot].add(split)
    matcher = ahocorasick.Automaton()
    for stem,splits in stems.items():
        if 'train' not in splits:
            matcher.add_word(stem,stem)
    matcher.make_automaton()
    embedded = {hit for stem,splits in stems.items() if 'train' in splits for _,hit in matcher.iter(stem)}
    physical = HERE/'duorc-ni-heldout-inputs.json.gz'
    claim = orjson.loads(gzip.open(physical).read())
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'_duorc_' in line:
                r = orjson.loads(line)
                bounds.setdefault(r['locator'],r['start'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    locators = {}
    counts = Counter()
    verified = []
    rejected = []
    for r in claim['ranges']:
        loc = r['locator']
        if loc not in locators:
            root = DATA/'tokenized_dfm11'/loc
            starts,mids,lens = (np.load(root/(k+'.npy')).astype('int64') for k in ('inst_start','resp_start','resp_len'))
            locators[loc] = {bounds[loc]+a:(bounds[loc]+m,bounds[loc]+m+n) for a,m,n in zip(starts,mids,lens,strict=True)}
        mid,end = locators[loc][r['start']]
        require(end==r['end'],'native end mismatch')
        text = ''.join(tok.decode(backing[r['start']:mid].tolist(),skip_special_tokens=False).split())
        if not any(hit not in embedded for _,hit in matcher.iter(text)):
            rejected.append(r)
            continue
        verified.append(r)
        counts.update(examples=1,tokens=r['end']-r['start'])
    result = dict(physical_sha256=sha(physical),publisher_files=files,counts=counts,backing=claim['backing'],ranges=verified,rejected=rejected)
    (HERE/'duorc-ni-independent-check.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
