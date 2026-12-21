"""Reconcile NI AdversarialQA task inputs with the original passage, question and answer."""
from collections import Counter, defaultdict
from hashlib import sha1,sha256
import gzip
from pathlib import Path
import sys
import zipfile

import orjson

from build import HERE, load, require, sha


def norm(s):
    return ' '.join(s.split())


def main(archive, paths):
    src = load(HERE/'adversarial-qa-source.json')
    require(sha(archive)==src['sha256'],'archive changed')
    passages = defaultdict(set)
    pairs = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            for article in orjson.loads(z.read('combined/'+split+'.json'))['data']:
                for p in article['paragraphs']:
                    txt = norm(p['context'])
                    passages[txt].add((split,article['title']))
                    for q in p['qas']:
                        pairs[txt,norm(q['question'])].append((split,q['id'],[norm(a['text']) for a in q['answers']]))
    blobs = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    result = {}
    for path in paths:
        name = path.stem.removeprefix('dfm16-')
        raw = path.read_bytes()
        blob = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        require(blob==blobs[name],'NI source changed')
        stats = Counter()
        rows = {}
        for r in orjson.loads(raw)['Instances']:
            if name.startswith('task1295_'):
                q,txt = r['input'].split(', Context: ',1)
            else:
                txt,q = r['input'].rsplit(' Question: ',1)
            txt,q = norm(txt),norm(q)
            refs = sorted(passages.get(txt,()))
            hits = pairs.get((txt,q),[])
            exact = [[s,ident] for s,ident,answers in hits if any(norm(v) in answers for v in r['output'])]
            origin = '+'.join(sorted({s for s,_ in refs})) or 'unresolved'
            stats[origin]+=1
            rows[r['id']] = dict(context_sha256=sha256(txt.encode()).hexdigest(),contexts=refs,questions=[[s,i] for s,i,_ in hits],answers=exact)
        result[name] = dict(blob=blob,summary=stats,rows=rows)
        print(name,stats,sum(bool(r['questions']) for r in rows.values()),sum(bool(r['answers']) for r in rows.values()))
    with (HERE/'adversarial-ni-origins.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(dict(archive_sha256=sha(archive),tasks=result)))


if __name__ == '__main__':
    main(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
