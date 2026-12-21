"""Replay flagged native prompts directly against Quoref development and training passages."""
import gzip
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    source = load(HERE/'quoref-source.json')
    require(sha(archive)==source['archive_sha256'], 'archive changed')
    splits = {}
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev'):
            raw = package.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json')
            splits[split] = {' '.join(p['context'].split()) for a in orjson.loads(raw)['data'] for p in a['paragraphs']}
    matcher = ahocorasick.Automaton()
    for passage in splits['dev']-splits['train']:
        matcher.add_word(passage, len(passage))
    matcher.make_automaton()
    findings = HERE/'quoref-ni-dev-physical.json'
    physical = load(findings)
    tokens = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    response_starts = {}
    for loc in physical['locators']:
        reference = DATA/'tokenized_dfm11'/loc
        starts, lengths = [np.load(reference/(name+'.npy')) for name in ('inst_start','inst_len')]
        response_starts[loc] = starts, lengths
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as f:
        for line in f:
            if b'task001_quoref' in line or b'task002_quoref' in line:
                r = orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    for training in splits['train']:
        require(next(matcher.iter(training),None) is None,'development passage embedded in training')
    ranges = []
    for loc, (starts,lengths) in response_starts.items():
        answers = np.load(DATA/'tokenized_dfm11'/loc/'resp_len.npy')
        for offset, plen, alen in zip(starts,lengths,answers,strict=True):
            start = bases[loc]+int(offset)
            mid = start+int(plen)
            prompt = ' '.join(tok.decode(tokens[start:mid].tolist(),skip_special_tokens=False).split())
            if next(matcher.iter(prompt),None) is not None:
                ranges.append(dict(locator=loc,start=start,end=mid+int(alen)))
    actual = {(r['start'],r['end']) for r in ranges}
    require(all((r['start'],r['end']) in actual for r in physical['ranges']), 'NI match not reproduced')
    receipt = dict(physical_sha256=sha(findings),archive_sha256=sha(archive),examples=len(ranges),
                   tokens=sum(r['end']-r['start'] for r in ranges),shared_contexts=len(splits['dev'] & splits['train']),ranges=ranges)
    (HERE/'quoref-ni-dev-verification.json').write_bytes(orjson.dumps(receipt)+b'\n')
    print({k:v for k,v in receipt.items() if k != "ranges"})


if __name__ == '__main__':
    main(Path(sys.argv[1]))
