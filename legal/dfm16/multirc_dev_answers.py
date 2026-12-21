"""Verify retained MultiRC development questions and gold answers in the native backing."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys
import zipfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha, write_rows
from flan_multirc import normalize


def plain(text):
    return ' '.join(text.split()).strip().rstrip('.').strip()


def main(archive):
    prior=load(HERE/'flan-multirc.json')
    extents=HERE/'flan-multirc-ranges.jsonl.gz'
    require(sha(extents)==prior['records_sha256'] and sha(archive)==prior['archive_sha256'],'source mismatch')
    with zipfile.ZipFile(archive) as z:
        dev,=[p for p in z.namelist() if '/dev_' in p]
        passages={r['id']:r['paragraph'] for r in json.loads(z.read(dev))['data']}
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    arrays={}
    matched=[]
    distinct=set()
    counts=Counter()
    with gzip.open(extents) as f:
        for record in map(orjson.loads,f):
            ids=set(record['passages']) & passages.keys()
            if not ids:
                continue
            name=record['locator']
            task=name.split('__',2)[-1].split('_')[0]
            if task not in ('task054','task1392'):
                continue
            if name not in arrays:
                arrays[name]=np.load(DATA/'tokenized_dfm11'/name/'inst_len.npy',mmap_mode='r')
            target=record['start']+int(arrays[name][record['row']])
            user=normalize(tok.decode(backing[record['start']:target].tolist(),False).removesuffix('<turn|>\n<|turn>model\n'))
            answer=plain(tok.decode(backing[target:record['end']].tolist(),False).rstrip().removesuffix('<turn|>'))
            hits=set()
            for pid in ids:
                paragraph=normalize(passages[pid]['text'])
                if paragraph not in user:
                    continue
                suffix=user.rsplit(paragraph,1)[-1].strip()
                for question in passages[pid]['questions']:
                    q=normalize(question['question'])
                    if not q or q not in suffix:
                        continue
                    tail=suffix.rsplit(q,1)[-1].strip()
                    tail=re.sub(r'\s*(?:Output|Answer|Ans|Solution|Response|Student|A)\s*:\s*$','',tail,flags=re.I).strip()
                    for i,opt in enumerate(question['answers']):
                        candidate=plain(opt['text'])
                        if not candidate:
                            continue
                        if task=='task054':
                            valid=tail in ('','.') and opt['isAnswer'] and answer==candidate
                        else:
                            valid=tail.startswith('<sep>') and plain(tail[5:])==candidate and answer.lower()==('yes' if opt['isAnswer'] else 'no')
                        if valid:
                            hits.add((pid,question['idx'],i))
            if len(hits)==1:
                pid,q,i=hits.pop()
                distinct.add((pid,q))
                matched.append(dict(start=record['start'],end=record['end'],locator=name,row=record['row'],
                                    passage=pid,question=q,option=i))
                counts[task]+=1
    out=HERE/'multirc-dev-answers.jsonl.gz'
    write_rows(out,matched)
    print(json.dumps(dict(records_sha256=sha(out),source_archive_sha256=sha(archive),backing=prior['backing'],
                          distinct_questions=len(distinct),occurrences=len(matched),occurrences_by_task=counts,
                          tokens=sum(r['end']-r['start'] for r in matched)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
