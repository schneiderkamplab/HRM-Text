"""Resolve complete NI source-field combinations against archived QASC rows."""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import gzip
import sys
import tarfile

import orjson

from build import HERE, load, require, sha


def form(text):
    return ' '.join(text.split()).rstrip('.?').strip()


def indexes(archive):
    result = defaultdict(lambda: defaultdict(set))
    with tarfile.open(archive) as package:
        for split in ('train','dev','test'):
            for line in package.extractfile(f'QASC_Dataset/{split}.jsonl'):
                r = orjson.loads(line)
                question = r['question']['stem']
                ident = split,r['id']
                if 'fact1' not in r:
                    continue
                choices = {c['label']:c['text'] for c in r['question']['choices']}
                answer = choices[r['answerKey']]
                for task, fields in {
                    '038': (r['fact1'],r['fact2'],r['combinedfact']),
                    '039': (r['fact1'],r['fact2']),
                    '040': (r['combinedfact'],question),
                    '041': (r['combinedfact'],question,answer),
                    '042': (r['combinedfact'],question,answer),
                    '1297': (r['fact1'],r['fact2'],r['formatted_question'],r['answerKey']),
                }.items():
                    result[task][tuple(map(form,fields))].add(ident)
    return result


def fields(task,row):
    q,answer = row['input'],row['output'][0]
    if task=='038':
        return [*q.removeprefix('Fact 1: ').split('Fact 2:',1),answer]
    if task=='039':
        return q.removeprefix('Sentence1: ').split('Sentence2:',1)
    if task=='040':
        return [q.removeprefix('Fact: '),answer]
    if task=='041':
        return [*q.removeprefix('Fact: ').split('Question:',1),answer]
    if task=='042':
        fact,rest = q.removeprefix('Fact: ').split('Question:',1)
        return [fact,*rest.split('Correct Answer:',1)]
    f1,rest = q.removeprefix('Fact1: ').split(', Fact2:',1)
    return [f1,*rest.split(', Question:',1),answer]


def main(archive, paths):
    require(sha(archive)==load(HERE/'qasc-source.json')['archive_sha256'],'archive mismatch')
    source = indexes(archive)
    blobs = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    tasks = {}
    for path in paths:
        name = path.stem.removeprefix('dfm16-')
        task = name.split('_')[0].removeprefix('task')
        if task not in source:
            continue
        raw = path.read_bytes()
        blob = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        require(blob==blobs[name],'task changed')
        rows = {}
        for r in orjson.loads(raw)['Instances']:
            key = tuple(map(form,fields(task,r)))
            rows[r['id']] = sorted(source[task].get(key,()))
        counts = Counter(','.join(sorted({s for s,_ in refs})) or 'unresolved' for refs in rows.values())
        tasks[name] = dict(blob=blob,rows=rows,counts=counts)
        print(name,counts)
    with (HERE/'qasc-ni-origins.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(dict(archive_sha256=sha(archive),tasks=tasks)))


if __name__ == '__main__':
    main(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
