"""Identify publisher processes in reordered and missing-step NI instances."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

from build import HERE, load, require, sha


def signature(steps):
    return tuple(sorted(s.strip() for s in steps if s.strip()))


def main(archive, tasks):
    source = load(HERE / 'wiqa-source.json')
    require(sha(archive) == source['archive_sha256'], 'WIQA archive mismatch')
    processes = defaultdict(set)
    ordered = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        for split, info in source['files'].items():
            data = z.read(split + '.jsonl')
            require(hashlib.sha256(data).hexdigest() == info['sha256'], 'member mismatch')
            for line in data.splitlines():
                row = json.loads(line)
                steps = row['question']['para_steps']
                ref = (split, row['metadata']['para_id'])
                processes[signature(steps)].add(ref)
                ordered[' '.join('-'+step.strip() for step in steps if step.strip())].add(ref)
                ordered[' '.join('-'+step for step in steps).strip()].add(ref)
                ordered[' '.join('-'+step.strip() for step in steps)].add(ref)
    receipt = dict(archive_sha256=source['archive_sha256'], tasks={})
    for number in (1548, 1549, 1727):
        path, = tasks.glob(f'task{number}_*.json')
        raw = path.read_bytes()
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        pins = load(HERE / 'flan-ni-tasks.json')
        require(any(v['task'] == path.stem and v['blob'] == blob for v in pins['rows']), 'NI task mismatch')
        rows = {}
        counts = Counter()
        task = json.loads(raw)
        examples = list(task['Instances'])
        for kind in ('Positive Examples', 'Negative Examples'):
            examples.extend(dict(row, id=f'{kind}/{i}') for i, row in enumerate(task[kind]))
        for row in examples:
            text = row['input'].strip()
            if number == 1548:
                # NI serialized the list without escaping apostrophes inside steps.
                steps = text[2:-2].split("', '") if text.startswith("['") and text.endswith("']") else []
            elif number == 1549:
                before, sep, after = text.partition('Where does the following step fit into the given list of steps:')
                steps = re.split(r'\(\d+\)', before)[1:] + [after] if sep else []
            if number == 1727:
                process, sep, _ = text.partition('Question:')
                key = process.strip().removeprefix('Process:').strip()
                refs = sorted(ordered.get(key, ())) if sep else []
            else:
                refs = sorted(processes.get(signature(steps), ()))
            require(row['id'] not in rows, 'duplicate NI id')
            rows[row['id']] = refs
            counts['+'.join(sorted({s for s,_ in refs})) or 'unresolved'] += 1
        receipt['tasks'][path.stem] = dict(blob=blob, counts=counts, instances=rows)
        print(path.stem, counts)
    (HERE / 'wiqa-ni-processes.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
