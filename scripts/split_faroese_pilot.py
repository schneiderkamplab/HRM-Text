"""Materialize disjoint English prompt splits and sealed reference files."""
import hashlib
import io
import json
import random
import re
from difflib import SequenceMatcher
from pathlib import Path

import pyarrow.parquet as pq
import requests

ROOT = Path('logs/analysis/faroese-grpo-pilot-v1')
REV = '852bfbe43aae52b32c116cc2b95d0e7ab98bb7b5'

def normalized(text):
    return ' '.join(re.findall(r'\w+', text.casefold()))

def related(a,b):
    return a == b or SequenceMatcher(None,a,b,autojunk=False).ratio() >= .85

def write(name,rows):
    raw=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    path=ROOT/(name+'.jsonl')
    if path.exists() and path.read_text()!=raw:
        raise ValueError(f'Existing split differs: {name}')
    path.write_text(raw)

def main():
    votes=json.loads((ROOT/'pair-screen-results.json').read_text())
    prompts=[json.loads(line) for line in (ROOT/'input/candidate-prompts.jsonl').read_text().splitlines()]
    refs={r['id']:r['reference'] for r in map(json.loads,(ROOT/'input/review-references.jsonl').read_text().splitlines())}
    rows=[r for r in prompts if all(votes[f"{r['id']}-{check}"]=='accept' for check in ('language','meaning'))]
    def source(r):return r['prompt'].split('\n\n',1)[1]
    groups=[]
    for r in rows:
        matches=[g for g in groups if any(related(normalized(source(r)),normalized(source(x))) or normalized(refs[r['id']])==normalized(refs[x['id']]) for x in g)]
        for g in matches:groups.remove(g)
        groups.append([r]+[x for g in matches for x in g])
    random.Random(20261204).shuffle(groups)
    dev=[];train=[]
    for group in groups:
        (dev if len(dev)<round(.2*len(rows)) else train).extend(group)
    write('train-prompts',train);write('development-prompts',dev)
    for name in ['ntrex-translation','flores200-translation']:
        url=f'https://huggingface.co/datasets/danish-foundation-models/faroese-dyna-instruct/resolve/{REV}/data/{name}/{name}.parquet'
        response=requests.get(url,timeout=60);response.raise_for_status()
        items=pq.read_table(io.BytesIO(response.content),columns=['id','messages']).to_pylist()
        random.Random(20261204).shuffle(items)
        chosen=[]
        for item in items:
            if name.startswith('flores') and 'devtest' not in item['id']:continue
            user,answer=item['messages']
            english=user['content'].split('\n\n',1)[1]
            if any(related(normalized(english),normalized(source(x))) for x in rows):continue
            chosen.append(dict(id=item['id'],english=english,reference=answer['content'],revision=REV))
            if len(chosen)==128:break
        assert len(chosen)==128
        write(name+'-evaluation',chosen)
    print(f'{len(train)} train, {len(dev)} development, 256 evaluation')
if __name__=='__main__':main()
