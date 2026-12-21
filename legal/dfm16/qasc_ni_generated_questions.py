"""Find QASC development questions generated from their original combined facts in NI 040."""
from collections import defaultdict, Counter
import gzip
from pathlib import Path
import re
import sys

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from qasc_ni_origins import indexes, form


def main(archive, task):
    require(sha(archive)==load(HERE/'qasc-source.json')['archive_sha256'],'archive mismatch')
    orig_file = HERE/'qasc-ni-origins.json.gz'
    native = orjson.loads(gzip.open(orig_file).read())['tasks'][task.stem.removeprefix('dfm16-')]
    from hashlib import sha1
    raw = task.read_bytes()
    require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==native['blob'],'NI 040 changed')
    publisher = indexes(archive)['040']
    questions = defaultdict(set)
    refs = {}
    for row in orjson.loads(raw)['Instances']:
        fact = ' '.join(row['input'].split())
        for output in row['output']:
            q = ' '.join(output.split())
            original = publisher.get((form(fact.removeprefix('Fact: ')),form(q)),set())
            if original and {s for s,_ in original}=={'dev'}:
                refs[fact,q] = sorted(original)
                questions[fact].add(q)
    ac = ahocorasick.Automaton()
    for fact in questions:
        ac.add_word(fact,fact)
    ac.make_automaton()
    bounds = {}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if b'__task040_qasc_question_generation' in line:
            row = orjson.loads(line)
            lo,hi = bounds.get(row['locator'],(row['start'],row['start']))
            require(hi==row['start'],'fragmented source')
            bounds[row['locator']] = lo,row['end']
    require(len(bounds)==2,'missing NI 040 variant')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    connector = re.compile(r'^[\s:>\-]*(?:(?:answer|a|ans|output|response|solution|student)[\s:>\-]*)?(?:<turn\|>\s*<\|turn>model\s*)?', re.I)
    records = []
    observed = Counter()
    for loc,(base,end) in bounds.items():
        a,b,c,d = [np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy')) for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==end-base and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        for lo,hi in zip(a,c+d,strict=True):
            lo,hi = base+int(lo),base+int(hi)
            text = ' '.join(tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False).split())
            hits = []
            for last,fact in ac.iter(text):
                tail = text[last+1:]
                bridge = connector.match(tail).group()
                for q in questions[fact]:
                    if tail[len(bridge):].startswith(q) and (len(tail)==len(bridge)+len(q) or not tail[len(bridge)+len(q)].isalnum()):
                        hits.append([last+1-len(fact), last+1+len(bridge)+len(q),refs[fact,q]])
                        observed[bridge]+=1
            if hits:
                records.append(dict(locator=loc,start=lo,end=hi,hits=hits))
    receipt = dict(backing=load(HERE/'backing.json')['digest'],archive_sha256=sha(archive),origins_sha256=sha(orig_file),bridges=observed,ranges=records)
    with (HERE/'qasc-ni-generated-development.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))
    print(len(records),sum(r['end']-r['start'] for r in records),observed)


if __name__ == '__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
