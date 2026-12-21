"""Check the frozen active QA in the 30 examples lacking an exclusive publisher plot."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import sys

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(publisher):
    source = HERE/'duorc-ni-answer-witnesses.json.gz'
    physical = HERE/'duorc-ni-independent-check.json'
    witnesses = orjson.loads(gzip.open(source).read())
    scan = load(physical)
    rows = scan['rejected']
    require(len(rows)==30,'residual scope changed')
    matches = defaultdict(list)
    for r in witnesses['rows'].values():
        matches[r['question']].append(r)
    matcher = ahocorasick.Automaton()
    for question in matches:
        matcher.add_word(question,question)
    matcher.make_automaton()
    training_answers = defaultdict(list)
    publisher_pairs = defaultdict(list)
    for name,digest in scan['publisher_files'].items():
        path = publisher/name
        require(sha(path)==digest,'publisher file changed')
        variant,split = path.stem.split('_')
        for movie in orjson.loads(path.read_bytes()):
            for qa in movie['qa']:
                question = ' '.join(qa['question'].split())
                if question in matches and split=='train':
                    training_answers[question].append((variant,movie['id'],qa['id'],qa['answers']))
                if question in matches:
                    for answer in qa['answers']:
                        publisher_pairs[question,' '.join(answer.split())].append((variant,split,movie['id'],qa['id']))
    origins = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'__task194_duorc' in line:
                r = orjson.loads(line)
                origins.setdefault(r['locator'],r['start'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    ends = {}
    results = []
    counts = Counter()
    for r in rows:
        loc = r['locator']
        if loc not in ends:
            root = DATA/'tokenized_dfm11'/loc
            starts,mids,lens = (np.load(root/(k+'.npy')).astype('int64') for k in ('inst_start','resp_start','resp_len'))
            base = origins[loc]
            ends[loc] = {base+a:(base+m,base+m+n) for a,m,n in zip(starts,mids,lens,strict=True)}
        mid,end = ends[loc][r['start']]
        require(end==r['end'],'native end mismatch')
        prompt = ' '.join(tok.decode(backing[r['start']:mid].tolist(),False).split())
        answer = tok.decode(backing[mid:end].tolist(),False).removesuffix('<turn|>\n').strip()
        for prefix in ('Output: ','Solution: ','Answer: '):
            answer = answer.removeprefix(prefix)
        answer = answer.removesuffix('\n****').strip()
        hits = [(pos,q) for pos,q in matcher.iter(prompt) if len(prompt)-pos<100]
        refs = []
        splits = set()
        question = ''
        if hits:
            _,question = max(hits,key=lambda t:(t[0],len(t[1])))
            for item in matches[question]:
                splits.update(item['global_question_splits'])
                refs.extend(w[:4] for w in item['witnesses'] if answer in w[-1])
        status = 'exclusive heldout answer' if refs and splits and 'train' not in splits else 'shared question' if refs else 'no answer witness'
        pairs = publisher_pairs.get((question,answer),[])
        if refs and any(ref[1]=='train' for ref in pairs):
            status = 'shared question and answer'
        counts[status] += 1
        results.append(dict(**r,question=question,answer=answer,splits=sorted(splits),refs=refs,publisher_pairs=pairs,training_answers=training_answers[question],status=status))
    result = dict(physical_sha256=sha(physical),source_sha256=sha(source),counts=counts,rows=results)
    (HERE/'duorc-ni-remaining-answers.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
