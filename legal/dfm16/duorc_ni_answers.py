"""Reconcile NI task 194 answers with DuoRC movie-specific QA and global question splits."""
from collections import Counter, defaultdict
from hashlib import sha1
import gzip
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha


def norm(text):
    return ' '.join(text.split())


def main(publisher, task_path):
    original = HERE/'duorc-ni-plots.json.gz'
    residual = HERE/'duorc-ni-residual-edits.json'
    plots = orjson.loads(gzip.open(original).read())
    info = plots['tasks'][task_path.stem]
    extra = load(residual)
    require(extra['origins_sha256']==sha(original),'plot evidence differs')
    index = defaultdict(list)
    global_splits = defaultdict(set)
    for name,digest in plots['publisher_files'].items():
        path = publisher/name
        require(sha(path)==digest,'publisher mismatch')
        variant,split = path.stem.split('_')
        for movie in orjson.loads(path.read_bytes()):
            for qa in movie['qa']:
                question = norm(qa['question'])
                global_splits[question].add(split)
                index[variant,split,movie['id'],question].append(qa)
    raw = task_path.read_bytes()
    require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI mismatch')
    rows = orjson.loads(raw)['Instances']
    result = {}
    counts = Counter()
    for r in rows:
        key = r['id']
        question = norm(r['input'].rsplit(', Question:',1)[-1])
        answers = {norm(a.removeprefix('Answer: ')) for a in r['output']}
        refs = info['rows'][key] or [v['publisher'] for v in extra['tasks'][task_path.stem][key]]
        witnesses = []
        for variant,split,mid,_ in refs:
            for qa in index[variant,split,mid,question]:
                common = sorted(answers & {norm(a) for a in qa['answers']})
                witnesses.append((variant,split,mid,qa['id'],common))
        splits = sorted(global_splits[question])
        result[key] = dict(question=question,global_question_splits=splits,witnesses=witnesses)
        counts.update(instances=1,question=bool(witnesses),answer=any(w[-1] for w in witnesses),
                      heldout_answer=bool(splits and 'train' not in splits and any(w[-1] for w in witnesses)))
    receipt = dict(origins_sha256=sha(original),residual_sha256=sha(residual),blob=info['blob'],counts=counts,rows=result)
    with (HERE/'duorc-ni-answer-witnesses.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))
    print(counts)


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
