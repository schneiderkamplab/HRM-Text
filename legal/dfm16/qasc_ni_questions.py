"""Find QASC held-out questions with their original choices or combined fact in NI prompts."""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
from pathlib import Path
import sys
import tarfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def norm(text):
    return ' '.join(text.split())


def source_inputs(path):
    source = load(HERE/'qasc-source.json')
    require(sha(path)==source['archive_sha256'], 'QASC archive changed')
    candidates = defaultdict(set)
    with tarfile.open(path) as archive:
        for split, record in source['splits'].items():
            data = archive.extractfile(f'QASC_Dataset/{split}.jsonl').read()
            require(sha256(data).hexdigest()==record['member_sha256'], 'split changed')
            for line in data.splitlines():
                row = orjson.loads(line)
                question = norm(row['question']['stem'])
                options = ' '.join('('+c['label']+') '+norm(c['text']) for c in row['question']['choices'])
                require(norm(row['formatted_question'])==norm(question+' '+options), 'options differ')
                candidates[norm(row['formatted_question'])].add((split,row['id'],'choices'))
                if 'combinedfact' in row:
                    fact = norm(row['combinedfact'])
                    for f in {fact, fact.rstrip('.')+'.'}:
                        for q in {question, question.rstrip('?')+'?'}:
                            candidates['Fact: '+f+' Question: '+q].add((split,row['id'],'fact'))
    matcher = ahocorasick.Automaton()
    for text, refs in candidates.items():
        if all(s!='train' for s,_,_ in refs):
            matcher.add_word(text,(text,sorted(refs)))
    matcher.make_automaton()
    return matcher


def main(archive):
    matcher = source_inputs(archive)
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as f:
        for line in f:
            if b'_qasc_' not in line or b'__task' not in line:
                continue
            row = orjson.loads(line)
            loc = row['locator']
            if '__task' not in loc or '_qasc_' not in loc:
                continue
            lo,hi = bounds.get(loc,(row['start'],row['start']))
            require(hi==row['start'],'fragmented NI locator')
            bounds[loc] = lo,row['end']
    require(len(bounds)==16 and {loc.split('__',2)[-1].split('_')[0] for loc in bounds}=={'task036','task037','task038','task039','task040','task041','task042','task1297'},'unexpected NI inventory')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summaries = {}
    for loc,(base,end) in bounds.items():
        a,b,c,d = [np.load(DATA/'tokenized_dfm11'/loc/(name+'.npy')) for name in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and end-base==c[-1]+d[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        summary = Counter()
        for start,mid,stop in zip(a,c,c+d,strict=True):
            start,mid,stop = [base+int(i) for i in (start,mid,stop)]
            prompt = norm(tok.decode(backing[start:mid].tolist(),skip_special_tokens=False))
            hits = []
            for last,(text,refs) in matcher.iter(prompt):
                after = prompt[last+1:last+2]
                if after and after.isalnum():
                    continue
                hits.append([last+1-len(text),last+1,refs])
            summary.update(examples=1,matches=bool(hits),matched_tokens=(stop-start)*bool(hits))
            if hits:
                records.append(dict(locator=loc,start=start,end=stop,hits=hits))
        summaries[loc] = summary
    report = dict(archive_sha256=sha(archive),backing=load(HERE/'inventory/receipt.json')['backing'],summaries=summaries,ranges=records)
    with (HERE/'qasc-ni-heldout-questions.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(report))
    print(sum(summaries.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
