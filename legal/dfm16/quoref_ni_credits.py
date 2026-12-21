"""Index source article credits for complete Quoref passages visible in NI prompts."""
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
    by_text = {}
    register_file = HERE/'quoref-article-register.jsonl.gz'
    from hashlib import sha256
    credits = {}
    with gzip.open(register_file,'rb') as f:
        for line in f:
            article = orjson.loads(line)
            for context in article['contexts']:
                credits[context['context_id']] = context['context_sha256']
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev'):
            raw = package.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json')
            for article in orjson.loads(raw)['data']:
                for p in article['paragraphs']:
                    text = p['context']
                    require(credits[p['context_id']]==sha256(text.encode()).hexdigest(),'article register mismatch')
                    by_text.setdefault(' '.join(text.split()),set()).add(p['context_id'])
    matcher = ahocorasick.Automaton()
    for passage, ids in by_text.items():
        matcher.add_word(passage,(len(passage),sorted(ids)))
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
    ranges = []
    for loc, (starts,lengths) in response_starts.items():
        answers = np.load(DATA/'tokenized_dfm11'/loc/'resp_len.npy')
        for offset, plen, alen in zip(starts,lengths,answers,strict=True):
            start = bases[loc]+int(offset)
            mid = start+int(plen)
            prompt = ' '.join(tok.decode(tokens[start:mid].tolist(),skip_special_tokens=False).split())
            witnesses = [[last+1-length,last+1,ids] for last,(length,ids) in matcher.iter(prompt)]
            ranges.append(dict(locator=loc,start=start,end=mid+int(alen),witnesses=witnesses))
    receipt = dict(physical_sha256=sha(findings),archive_sha256=sha(archive),register_sha256=sha(register_file),
                   backing=physical['backing'],examples=len(ranges),matched=sum(bool(r['witnesses']) for r in ranges),
                   matched_tokens=sum(r['end']-r['start'] for r in ranges if r['witnesses']),ranges=ranges)
    with (HERE/'quoref-ni-article-credits.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))
    print({k:v for k,v in receipt.items() if k != 'ranges'})


if __name__ == '__main__':
    main(Path(sys.argv[1]))
