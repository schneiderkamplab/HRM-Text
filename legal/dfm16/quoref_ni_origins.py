"""Reconcile NI Quoref instances against both publisher splits."""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import sys
import zipfile

import orjson

from build import HERE, load, require, sha
from quoref_native import norm


def main(archive, tasks):
    source = load(HERE/'quoref-source.json')
    require(sha(archive)==source['archive_sha256'], 'publisher archive changed')
    context_splits = defaultdict(set)
    candidates = defaultdict(list)
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev'):
            data = orjson.loads(package.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json'))['data']
            for article in data:
                for paragraph in article['paragraphs']:
                    context = norm(paragraph['context'])
                    contexts = {context, context if context.endswith('.') else context+'.'}
                    for rendered in contexts:
                        context_splits[rendered].add(split)
                    for q in paragraph['qas']:
                        question = norm(q['question'])
                        for rendered in contexts:
                            for rendered_q in {question, question if question.endswith('?') else question+'?'}:
                                candidates[rendered,rendered_q].append((split,q['id']))
    register = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    results = {}
    for task in tasks:
        raw = task.read_bytes()
        name = task.stem.removeprefix('dfm16-')
        blob = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        require(blob==register[name], 'NI source blob mismatch')
        rows = {}
        dev_only_inputs = []
        for r in orjson.loads(raw)['Instances']:
            passage = r['input'].removeprefix('Passage: ')
            if name.startswith('task002_'):
                passage, question = passage.rsplit('Question:',1)
            else:
                question = r['output'][0]
            hits = candidates[norm(passage),norm(question)]
            if hits and {h[0] for h in hits}=={'dev'} and (name.startswith('task002_') or context_splits[norm(passage)]=={'dev'}):
                dev_only_inputs.append(r['id'])
            rows[r['id']] = [[split, ident] for split, ident in hits]
        counts = Counter(','.join(sorted({s for s,_ in hits})) or 'unresolved' for hits in rows.values())
        print(name, counts)
        results[name] = dict(blob=blob, counts=counts, dev_only_inputs=dev_only_inputs, rows=rows)
    (HERE/'quoref-ni-origins.json').write_bytes(orjson.dumps(dict(archive_sha256=source['archive_sha256'],tasks=results))+b'\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]), list(map(Path,sys.argv[2:])))
