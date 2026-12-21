"""Resolve incomplete few-shot task credits within their template boundaries."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
from tokenizers import Tokenizer
from build import BACK, HERE, load, require, sha


def main(archive):
    source = load(HERE/'adversarial-qa-source.json')
    require(sha(archive)==source['sha256'],'archive changed')
    register = load(HERE/'adversarial-qa-attribution.json')['passages']
    index = {r['passage_sha256']:i for i,r in enumerate(register)}
    terms = defaultdict(set)
    questions = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        for folder in ('1_dbidaf','2_dbert','3_droberta'):
            for split in ('train','dev','test'):
                for article in json.loads(z.read(f'{folder}/{split}.json'))['data']:
                    for para in article['paragraphs']:
                        text = para['context']
                        i = index[hashlib.sha256(text.encode()).hexdigest()]
                        words = text.split()
                        for pos in range(0,len(words)-15,12):
                            terms[' '.join(words[pos:pos+16])].add(i)
                        questions[folder[2:],i].update(' '.join(q['question'].split()) for q in para['qas'])
    matcher = ahocorasick.Automaton()
    for term,ids in terms.items():
        matcher.add_word(term,ids)
    matcher.make_automaton()
    markers = dict(answer_the_following_q='Given the following passage',based_on='Extract the answer to the question from the following context.',
                   generate_question='I want to test the ability of students to read a passage',question_context_answer='Question: "',
                   tell_what_it_is='I know that the answer to the question "')
    path = HERE/'adversarial-qa-credit-coverage.json'
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = []
    counts = Counter()
    for name,i,lo,hi,n,_ in load(path)['exceptions']:
        marker = next(v for k,v in markers.items() if name.endswith('_'+k+'.parquet'))
        family = name.split('__adversarial_qa_')[1].split('_')[0]
        text = tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False)
        chunks = ' '.join(text.split()).split(marker)[1:]
        require(len(chunks)==n,'framing changed')
        slots = []
        for chunk in chunks:
            candidates = {j for _,ids in matcher.iter(chunk) for j in ids}
            qualified = [j for j in sorted(candidates) if any(q in chunk for q in questions[family,j])]
            slots.append(dict(fragment=sorted(candidates),fragment_and_question=qualified))
            counts[len(qualified)] += 1
        out.append([name,i,lo,hi,slots])
    (HERE/'adversarial-qa-few-residual.json').write_text(json.dumps(dict(coverage_sha256=sha(path),counts=counts,rows=out))+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
