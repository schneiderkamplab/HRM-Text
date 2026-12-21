"""Identify complete MultiRC v2 passages in retained NIv2 prompts and targets."""
from collections import Counter, defaultdict
import gzip
import html
import json
from pathlib import Path
import re
import sys
import zipfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha, write_rows


def normalize(text):
    text=html.unescape(re.sub(r'<(?:br\s*/?|/?b)>',' ',text,flags=re.I))
    text=re.sub(r'\bSent\s+\d+\s*:', ' ',text,flags=re.I)
    return ' '.join(text.split())


def main(archive):
    passages={}
    texts=defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for path in z.namelist():
            split=Path(path).name.split('_')[0]
            for row in json.loads(z.read(path))['data']:
                identifier=row['id']
                text=normalize(row['paragraph']['text'])
                require(identifier not in passages and len(text)>50,'ambiguous or short source passage')
                passages[identifier]=split
                texts[text].append(identifier)
    matcher=ahocorasick.Automaton()
    for text,ids in texts.items():
        matcher.add_word(text,ids)
    matcher.make_automaton()
    with gzip.open(HERE/'flan-ni-sources.jsonl.gz') as f:
        tasks={r['task'] for r in map(orjson.loads,f) if r['sources']==['multirc']}
    inv=load(HERE/'flan-ni-tasks.json')
    names={f"{variant}__{r['task']}.parquet" for r in inv['rows'] if r['task'] in tasks for variant in r['tokens_by_variant']}
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'multirc' not in line:
                continue
            r=orjson.loads(line)
            if r['locator'] in names:
                lo,hi=bases.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'disjoint source')
                bases[r['locator']]=(lo,r['end'])
    require(set(bases)==names,'missing source extent')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    counts=Counter()
    matched_ids=set()
    rows=[]
    for name,(lo,hi) in sorted(bases.items()):
        folder=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        for i in range(len(a)):
            start,target,stop=lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i])
            ids=set()
            for left,right in ((start,target),(target,stop)):
                text=normalize(tok.decode(backing[left:right].tolist(),False))
                ids.update(identifier for _,group in matcher.iter(text) for identifier in group)
            counts['scanned_rows']+=1
            if ids:
                matched_ids.update(ids)
                rows.append(dict(start=start,end=stop,locator=name,row=i,passages=sorted(ids)))
                counts['matched_rows']+=1
                counts['matched_tokens']+=stop-start
                if any(passages[k]=='dev' for k in ids):
                    counts['with_dev_passage']+=1
                    counts['tokens_with_dev_passage']+=stop-start
    out=HERE/'flan-multirc-ranges.jsonl.gz'
    write_rows(out,sorted(rows,key=lambda x:x['start']))
    print(json.dumps(dict(archive_url='https://cogcomp.seas.upenn.edu/multirc/data/mutlirc-v2.zip',
                          archive_sha256=sha(archive),records_sha256=sha(out),backing=inv['backing'],tasks=sorted(tasks),
                          counts=counts,matched_passages={k:passages[k] for k in sorted(matched_ids)}),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
