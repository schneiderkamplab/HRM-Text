"""Compare answerability labels to original AdversarialQA questions within and outside each context."""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha1
from pathlib import Path
import gzip
import sys
import zipfile

import orjson

from build import HERE, load, require, sha


def norm(t):
    return ' '.join(t.split())


def main(archive, task):
    origins_file = HERE/'adversarial-ni-origins.json.gz'
    origins = orjson.loads(gzip.open(origins_file).read())
    require(sha(archive)==origins['archive_sha256'],'source archive changed')
    raw = task.read_bytes()
    item = origins['tasks'][task.stem.removeprefix('dfm16-')]
    require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['blob'],'NI source changed')
    by_question = defaultdict(list)
    by_context = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            for article in orjson.loads(z.read('combined/'+split+'.json'))['data']:
                for p in article['paragraphs']:
                    context = norm(p['context'])
                    for q in p['qas']:
                        text = norm(q['question'])
                        rec = split,q['id'],[norm(a['text']) for a in q['answers']]
                        by_question[text].append((context,rec))
                        by_context[context].append((text,rec))
    summary = Counter()
    rows = []
    for r in orjson.loads(raw)['Instances']:
        context,question = map(norm,r['input'].rsplit(' Question: ',1))
        label, = r['output']
        same = [rec for c,rec in by_question[question] if c==context]
        other = [rec for c,rec in by_question[question] if c!=context]
        require(all(answers and any(a in context for a in answers) for _,_,answers in same),'source answer missing')
        category = 'same_context_answer' if same else 'question_elsewhere' if other else 'unmatched_question'
        summary[label+'_'+category]+=1
        record = dict(id=r['id'],label=label,category=category,
                      same=[[s,i] for s,i,_ in same],other=[[s,i] for s,i,_ in other])
        if label=='True' and not same:
            score,text,rec = max((SequenceMatcher(None,question,q,autojunk=False).ratio(),q,rec) for q,rec in by_context[context])
            record['closest_same_context_question'] = dict(split=rec[0],id=rec[1],similarity=score,exact=False)
        rows.append(record)
    out = dict(origins_sha256=sha(origins_file),archive_sha256=sha(archive),task_blob=item['blob'],summary=summary,rows=rows)
    with (HERE/'adversarial-ni-answerability.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(summary)


if __name__ == '__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
