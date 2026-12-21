"""Trace complete AdversarialQA paragraphs in frozen Natural Instructions prompts to publisher splits."""
from collections import Counter, defaultdict
from hashlib import sha256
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
    source = load(HERE/'adversarial-qa-source.json')
    require(sha(archive)==source['sha256'],'archive changed')
    contexts = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            member = 'combined/'+split+'.json'
            raw = z.read(member)
            require(sha256(raw).hexdigest()==source['files'][member]['sha256'],'archive member mismatch')
            for article in orjson.loads(raw)['data']:
                for p in article['paragraphs']:
                    contexts[' '.join(p['context'].split())].add((split,article['title']))
    matcher = ahocorasick.Automaton()
    register = {}
    for text,refs in contexts.items():
        key = sha256(text.encode()).hexdigest()
        register[key] = sorted(refs)
        matcher.add_word(text,(len(text),key))
    matcher.make_automaton()
    # Disallow a held-out match caused only by a shorter paragraph contained in training.
    embedded_in_train = set()
    for text,refs in contexts.items():
        if any(s=='train' for s,_ in refs):
            embedded_in_train.update(h for _,(_,h) in matcher.iter(text))
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'__task1295_adversarial_qa' in line or b'__task1640_aqa1.0' in line:
                r = orjson.loads(line)
                lo,hi = bounds.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'fragmented NI locator')
                bounds[r['locator']] = lo,r['end']
    require(bounds and all(any(k in loc for loc in bounds) for k in ('task1295_','task1640_')),'missing NI task')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    all_rows = []
    summary = {}
    for loc,(base,end) in bounds.items():
        a,b,c,d = [np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy')) for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and end-base==c[-1]+d[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        counts = Counter()
        for lo,mid,hi in zip(a,c,c+d,strict=True):
            lo,mid,hi = [base+int(i) for i in (lo,mid,hi)]
            text = ' '.join(tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False).split())
            hits = [[stop+1-size,stop+1,h] for stop,(size,h) in matcher.iter(text)]
            heldout = any(h not in embedded_in_train for _,_,h in hits)
            all_rows.append(dict(locator=loc,start=lo,end=hi,hits=hits,heldout=heldout))
            counts.update(rows=1,matched=bool(hits),heldout=heldout,heldout_tokens=(hi-lo)*heldout)
        summary[loc] = counts
    data = dict(backing=load(HERE/'backing.json')['digest'],archive_sha256=sha(archive),locators=summary,contexts=register,ranges=all_rows)
    with (HERE/'adversarial-ni-physical-contexts.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(data))
    print(sum(summary.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
