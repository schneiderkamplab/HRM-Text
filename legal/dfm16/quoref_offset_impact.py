"""Measure publisher answer-offset issues for responses actually selected by FLAN."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha


def main(archive):
    source=HERE/'quoref-source.json'
    require(sha(archive)==load(source)['archive_sha256'],'Quoref archive changed')
    offset_file=HERE/'quoref-answer-offset-review.json'
    review=load(offset_file)
    require(review['archive_sha256']==sha(archive),'offset review changed')
    affected={(r['split'],r['question_id']) for r in review['spans']}
    choices=defaultdict(lambda:defaultdict(set))
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev'):
            for art in orjson.loads(package.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json'))['data']:
                for para in art['paragraphs']:
                    context=para['context']
                    for q in para['qas']:
                        key=split,q['id']
                        if key in affected:
                            for answer in q['answers']:
                                pos=answer['answer_start']
                                value=answer['text']
                                status='valid_offset' if pos>=0 and context[pos:pos+len(value)]==value else 'incorrect_offset'
                                choices[key][' '.join(value.split())].add(status)
    index=HERE/'quoref-zero-shot-strict.jsonl.gz'
    require(sha(index)==load(HERE/'quoref-zero-shot-strict.json')['records_sha256'],'native assignments changed')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    totals=Counter()
    ids=set()
    for a,b,c,hits in map(orjson.loads,gzip.open(index)):
        keys={(s,q) for s,cid,q,mode in hits}
        if len(keys)!=1 or not keys<=affected:
            continue
        key=keys.pop()
        response=tok.decode(backing[b:c].tolist(),skip_special_tokens=False).rstrip()
        require(response.endswith('<turn|>'),'answer framing changed')
        value=' '.join(response.removesuffix('<turn|>').split())
        statuses=choices[key][value]
        require(bool(statuses),'missing answer span')
        kind='+'.join(sorted(statuses))
        ids.add(key)
        totals[kind+'_rows']+=1
        totals[kind+'_response_tokens']+=c-b
    result=dict(index_sha256=sha(index),offset_review_sha256=sha(offset_file),unique_questions=len(ids),counts=totals)
    (HERE/'quoref-native-offset-impact.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    main(Path(sys.argv[1]))
