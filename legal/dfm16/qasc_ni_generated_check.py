"""Verify every claimed development fact/question pair directly from its archive row."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys
import tarfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def form(s):
    return ' '.join(s.split()).rstrip('.?').strip()


def main(path):
    evidence = HERE/'qasc-ni-generated-development.json.gz'
    claim = orjson.loads(gzip.open(evidence).read())
    require(claim['archive_sha256']==sha(path)==load(HERE/'qasc-source.json')['archive_sha256'],'source mismatch')
    provenance = defaultdict(set)
    development = {}
    with tarfile.open(path) as archive:
        for split in ('train','dev'):
            for line in archive.extractfile(f'QASC_Dataset/{split}.jsonl'):
                row = orjson.loads(line)
                pair = form(row['combinedfact']),form(row['question']['stem'])
                provenance[pair].add(split)
                if split=='dev':
                    development[row['id']] = pair
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        bases = {}
        for line in f:
            if b'__task040_qasc_question_generation' in line:
                r = orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    indices = {loc:[np.load(DATA/'tokenized_dfm11'/loc/(k+'.npy')) for k in ('inst_start','resp_start','resp_len')] for loc in bases}
    counts = Counter()
    seen = set()
    allowed = {'','a:','answer:','solution:','output:','student:'}
    for r in claim['ranges']:
        lo,hi,loc = r['start'],r['end'],r['locator']
        a,c,d = indices[loc]
        base = bases[loc]
        i = a.searchsorted(lo-base)
        require(lo==base+a[i] and hi==base+c[i]+d[i] and lo not in seen,'native boundary mismatch')
        seen.add(lo)
        text = ' '.join(tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False).split())
        kinds = set()
        for start,end,refs in r['hits']:
            excerpt = text[start:end]
            require(excerpt.startswith('Fact: '),'fact prefix missing')
            for split, ident in refs:
                require(split=='dev','unexpected source split')
                fact,q = development[ident]
                require(provenance[fact,q]=={'dev'},'shared pair')
                passage = excerpt.removeprefix('Fact: ')
                require(passage.startswith(fact),'original fact missing')
                tail = passage[len(fact):].lstrip('.? ')
                require(form(tail).endswith(q),'original question missing')
                wrapper = form(tail)[:-len(q)].strip()
                boundary = '<turn|> <|turn>model'
                kind = 'active' if boundary in wrapper else 'demo'
                require(wrapper.removesuffix(boundary).strip().lower() in allowed,'unexpected intervening material')
                kinds.add(kind)
        require(kinds,'no witnesses')
        counts['+'.join(sorted(kinds))]+=1
    out = dict(source_sha256=sha(evidence),archive_sha256=sha(path),backing=claim['backing'],examples=len(seen),
               tokens=sum(r['end']-r['start'] for r in claim['ranges']),roles=counts)
    (HERE/'qasc-ni-generated-check.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(out)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
