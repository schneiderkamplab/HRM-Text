"""Reconcile QuaRel NI rewrites against original questions, printed options and split IDs."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import sys
import zipfile

from build import HERE, load, require, sha


def norm(text):
    return ' '.join(re.sub(r'\s*\(([AB])\)\s*', r' (\1) ', text).split())


def main(archive, tasks):
    source = load(HERE/'quarel-source.json')
    require(sha(archive)==source['archive_sha256'],'QuaRel archive mismatch')
    catalogue = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for split, info in source['splits'].items():
            data = z.read(f'quarel-dataset-v1/quarel-v1-{split}.jsonl')
            require(sha256(data).hexdigest()==info['sha256'],'split mismatch')
            for line in data.splitlines():
                r = json.loads(line)
                question = norm(r['question'])
                parts = re.split(r'\s*\([AB]\)\s*',question)
                if len(parts)==3:
                    for key in {question,parts[0]}:
                        catalogue[key].append((split,r['id'],r['answer_index'],parts[1:]))
    receipt = dict(archive_sha256=source['archive_sha256'],tasks={})
    pins = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    for number in range(1378,1384):
        path, = tasks.glob(f'task{number}_*.json')
        raw = path.read_bytes()
        blob = sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        require(blob==pins[path.stem],'NI task mismatch')
        task = json.loads(raw)
        rows = list(task['Instances'])
        for group in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(task[group]))
        counts = Counter()
        records = {}
        for r in rows:
            text = norm(r['input']).removeprefix('Sentence: ').replace(' Question: ',' ',1)
            refs = catalogue.get(text,[])
            answer = r['output'] if isinstance(r['output'],str) else r['output'][0]
            alternatives = []
            for split,qid,correct,options in refs:
                target = 1-correct if number in (1379,1381,1383) else correct
                label = 'AB'[target] if number in (1380,1381) else options[target]
                alternatives.append((split,qid,label))
            records[r['id']] = alternatives
            key = '+'.join(sorted({s for s,_,_ in alternatives})) or 'unresolved'
            counts[key] += 1
            if alternatives and all(norm(label)!=norm(answer) for _,_,label in alternatives):
                counts['different_answer'] += 1
        receipt['tasks'][path.stem] = dict(blob=blob,rows=records,counts=counts)
        print(path.stem,counts)
    (HERE/'quarel-ni-origins.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
