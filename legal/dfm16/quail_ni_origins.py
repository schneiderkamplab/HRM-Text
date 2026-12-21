"""Trace Natural Instructions QuAIL pairs to the pinned original XML."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).parent


def normalize(text):
    return ' '.join(text.translate(str.maketrans({'“':'"', '”':'"', '’':"'", '‘':"'"})).split())


def main(checkout, tasks):
    index = defaultdict(list)
    manifest = json.loads((HERE/'quail-source.json').read_text())
    for name, metadata in manifest['archives'].items():
        path = checkout/name
        assert sha256(path.read_bytes()).hexdigest() == metadata['sha256']
        split = path.stem.split('_')[-2]
        for passage in ET.parse(path).findall('./text'):
            for question in passage.findall('./questions/q'):
                key = normalize(passage.findtext('text_body')), normalize(question.text)
                answer = normalize(question.findtext('a[@correct="True"]'))
                index[key].append((split, passage.get('id'), question.get('id'), answer))

    register = json.loads((HERE/"flan-ni-tasks.json").read_text())
    blobs = {r["task"]: r["blob"] for r in register["rows"]}
    results = {}
    for task in tasks:
        rows = {}
        raw = task.read_bytes()
        blob = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert blob == blobs[task.stem.removeprefix('dfm16-')]
        for row in json.loads(raw)['Instances']:
            if 'task886_' in task.name:
                passage, question = row['input'], row['output'][0]
                answer = None
            else:
                assert 'task887_' in task.name
                passage, question = row['input'].rsplit(' Question: ', 1)
                answer = normalize(row['output'][0])
            hits = index[normalize(passage), normalize(question)]
            rows[row['id']] = [hit[:3] for hit in hits if answer is None or hit[3] == answer]
        results[task.name.removeprefix('dfm16-')] = dict(blob=blob, sha256=sha256(raw).hexdigest(), rows=rows)
        print(task.name, Counter(tuple(sorted({h[0] for h in hits})) for hits in rows.values()))
    (HERE/'quail-ni-origins.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]), list(map(Path, sys.argv[2:])))
