"""Independently verify claimed NI spans using publisher question stems and native boundaries."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import re
import sys
import zipfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def clean(text):
    return ' '.join(text.replace(' Question: ', ' ').split())


def main(archive):
    source = load(HERE/'quarel-source.json')
    require(sha(archive)==source['archive_sha256'],'source mismatch')
    stems = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        for split in source['splits']:
            for line in z.open(f'quarel-dataset-v1/quarel-v1-{split}.jsonl'):
                stem = clean(orjson.loads(line)['question'].split('(A)',1)[0])
                stems[stem].add(split)
    matcher = ahocorasick.Automaton()
    for stem,splits in stems.items():
        if 'train' not in splits:
            matcher.add_word(stem,stem)
    matcher.make_automaton()
    embedded = {hit for stem,splits in stems.items() if 'train' in splits for _,hit in matcher.iter(stem)}
    physical = HERE/'quarel-ni-heldout-inputs.json.gz'
    claim = orjson.loads(gzip.open(physical).read())
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'_quarel_' in line:
                r = orjson.loads(line)
                bounds.setdefault(r['locator'],r['start'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    locators = {}
    counts = Counter()
    for r in claim['ranges']:
        loc = r['locator']
        if loc not in locators:
            root = DATA/'tokenized_dfm11'/loc
            starts,mids,lens = (np.load(root/(k+'.npy')).astype('int64') for k in ('inst_start','resp_start','resp_len'))
            locators[loc] = {bounds[loc]+a:(bounds[loc]+m,bounds[loc]+m+n) for a,m,n in zip(starts,mids,lens,strict=True)}
        mid,end = locators[loc][r['start']]
        require(end==r['end'],'native end mismatch')
        text = clean(tok.decode(backing[r['start']:mid].tolist(),skip_special_tokens=False))
        require(any(hit not in embedded for _,hit in matcher.iter(text)),'publisher stem missing')
        counts.update(examples=1,tokens=r['end']-r['start'])
    result = dict(physical_sha256=sha(physical),archive_sha256=sha(archive),counts=counts)
    (HERE/'quarel-ni-independent-check.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
