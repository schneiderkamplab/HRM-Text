"""Check ordered passage credits against each task within the retained examples."""
from collections import Counter
import gzip
import hashlib
from itertools import islice
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
from tokenizers import Tokenizer
from build import BACK, HERE, load, require, sha


def main(archive):
    receipt = load(HERE/'adversarial-qa-example-credits.json')
    index = HERE/'adversarial-qa-example-credits.jsonl.gz'
    register = HERE/'adversarial-qa-attribution.json'
    require(sha(index)==receipt['records_sha256'] and sha(register)==receipt['credit_register_sha256'],'credit index changed')
    require(sha(archive)==load(HERE/'adversarial-qa-source.json')['sha256'],'archive changed')
    with zipfile.ZipFile(archive) as z:
        contexts = {hashlib.sha256(p['context'].encode()).hexdigest():' '.join(p['context'].split())
                    for split in ('train','dev','test') for a in json.loads(z.read('combined/'+split+'.json'))['data']
                    for p in a['paragraphs']}
    passages = [contexts[r['passage_sha256']] for r in load(register)['passages']]
    partial = {r['start'] for r in load(HERE/'adversarial-qa-partial-attribution.json')['rows']}
    markers = dict(answer_the_following_q='Given the following passage',based_on='Extract the answer to the question from the following context.',
                   generate_question='I want to test the ability of students to read a passage',question_context_answer='Question: "',
                   tell_what_it_is='I know that the answer to the question "')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    counts = Counter()
    exceptions = []
    with gzip.open(index) as stream:
        while batch := list(map(json.loads,islice(stream,128))):
            texts = tok.decode_batch([backing[lo:hi].tolist() for _,_,lo,hi,_ in batch],skip_special_tokens=False)
            for (name,i,lo,hi,credits),text in zip(batch,texts,strict=True):
                counts['examples'] += 1
                counts['tokens'] += hi-lo
                marker = next(v for k,v in markers.items() if name.endswith('_'+k+'.parquet'))
                chunks = ' '.join(text.split()).split(marker)[1:]
                if lo in partial and len(chunks)==len(credits)==1:
                    counts['partial_single_task'] += 1
                elif len(chunks)==len(credits) and all(passages[j] in chunk for j,chunk in zip(credits,chunks)):
                    counts['fully_aligned_examples'] += 1
                    counts['fully_aligned_tasks'] += len(chunks)
                else:
                    exceptions.append([name,i,lo,hi,len(chunks),credits])
    require(counts['examples']==629807 and counts['tokens']==369922146,'native totals changed')
    (HERE/'adversarial-qa-credit-coverage.json').write_text(json.dumps(dict(records_sha256=sha(index),counts=counts,exceptions=exceptions))+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]))
