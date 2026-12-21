"""Verify the corrected QuaRel race demonstration and measure additional physical coverage."""
from collections import Counter
import gzip
from hashlib import sha1
from pathlib import Path
import sys
import zipfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from quarel_ni_origins import norm


def main(archive, tasks):
    origins_file = HERE/'quarel-ni-origins.json'
    origins = load(origins_file)['tasks']
    source = load(HERE/'quarel-source.json')
    require(sha(archive)==source['archive_sha256'],'source mismatch')
    old = 'Which one one the race?'
    new = 'Which one won the race?'
    with zipfile.ZipFile(archive) as z:
        records = [(split,orjson.loads(line)) for split in source['splits']
                   for line in z.open(f'quarel-dataset-v1/quarel-v1-{split}.jsonl')]
    split,row = next((s,r) for s,r in records if r['id']=='QuaRel_V1_B4_0070')
    prompt = row['question']
    require(split=='dev' and prompt.count(old)==1,'publisher witness changed')
    stems = [norm(prompt.split('(A)')[0].replace(old,v)) for v in (old,new)]
    require(all(stem not in norm(r['question']) for s,r in records if s=='train' for stem in stems),'training overlap')
    corrected = prompt.replace(old,new)
    demos = {}
    for name, info in origins.items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI mismatch')
        i, = [i for i in range(len(orjson.loads(raw)['Positive Examples'])) if not info['rows'][f'Positive Examples/{i}']]
        demo = orjson.loads(raw)['Positive Examples'][i]['input']
        text = norm(demo).removeprefix('Sentence: ').replace(' Question: ',' ',1)
        require(text in (norm(corrected),norm(corrected.split('(A)')[0])),'corrected question differs')
        demos[name] = ' '.join(demo.split())
    prior_file = HERE/'quarel-ni-heldout-inputs.json.gz'
    prior = orjson.loads(gzip.open(prior_file).read())
    existing = {(r['start'],r['end']) for r in prior['ranges']}
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'_quarel_' in line:
                r = orjson.loads(line)
                if any(n in r['locator'] for n in demos):
                    bounds.setdefault(r['locator'],r['start'])
    require(set(bounds)==set(prior['locators']),'locator coverage changed')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    counts = Counter()
    additional = []
    for loc,base in bounds.items():
        demo, = [v for k,v in demos.items() if k in loc]
        root = DATA/'tokenized_dfm11'/loc
        starts,mids,lens = (np.load(root/(k+'.npy')).astype('int64') for k in ('inst_start','resp_start','resp_len'))
        for start,mid,length in zip(starts,mids,lens,strict=True):
            lo,mid,hi = int(base+start),int(base+mid),int(base+mid+length)
            text = ' '.join(tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False).split())
            counts['scanned'] += 1
            if 'cheetah was having a 100m race against a rabbit' in text or 'Which one won the race?' in text:
                counts['distinctive_fragment'] += 1
            if demo in text:
                counts.update(examples=1,tokens=hi-lo,occurrences=text.count(demo))
                if (lo,hi) not in existing:
                    additional.append(dict(locator=loc,start=lo,end=hi))
                    counts.update(additional_examples=1,additional_tokens=hi-lo)
    result = dict(archive_sha256=sha(archive),origins_sha256=sha(origins_file),prior_sha256=sha(prior_file),
                  backing=prior['backing'],publisher_id=row['id'],publisher_phrase=old,ni_phrase=new,counts=counts,ranges=additional)
    (HERE/'quarel-ni-corrected-demo.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
