"""Scan every frozen NI prompt for publisher plots exclusive to development or test."""
from collections import Counter, defaultdict
from hashlib import sha256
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
    original = load(HERE/'duorc-ni-independent-check.json')
    require(original['physical_sha256']==sha(physical),'initial scan changed')
    expected = {(r['start'],r['end']) for r in original['ranges']}
    seen = set()
    additional = []
    counts = Counter()
    for loc,stats in claim['locators'].items():
        root = DATA/'tokenized_dfm11'/loc
        starts,mids,lens = (np.load(root/(k+'.npy')).astype('int64') for k in ('inst_start','resp_start','resp_len'))
        base = bounds[loc]
        require(len(starts)==stats['rows'] and starts[0]==0 and mids[-1]+lens[-1]==stats['tokens'],'locator mismatch')
        for a,b,n in zip(starts,mids,lens,strict=True):
            lo,mid,hi = int(base+a),int(base+b),int(base+b+n)
            text = ''.join(tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False).split())
            hits = {hit for _,hit in matcher.iter(text) if hit not in embedded}
            counts['scanned'] += 1
            if hits:
                counts.update(matched=1,tokens=hi-lo)
                if (lo,hi) in expected:
                    seen.add((lo,hi))
                else:
                    additional.append(dict(locator=loc,start=lo,end=hi,plot_sha256=sorted(sha256(hit.encode()).hexdigest() for hit in hits)))
                    counts.update(additional=1,additional_tokens=hi-lo)
    require(expected==seen,'initial publisher matches missing')
    result = dict(physical_sha256=sha(physical),publisher_files=files,backing=claim['backing'],counts=counts,ranges=additional)
    (HERE/'duorc-ni-additional-plots.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
