"""Identify complete DuoRC plots in pinned Natural Instructions tasks."""
from collections import Counter, defaultdict
from hashlib import sha1
import gzip
from pathlib import Path
import sys

import ahocorasick
import orjson

from build import HERE, load, require, sha


def main(publisher, tasks):
    files = load(HERE/'duorc-split-check.json')['publisher_files']
    catalogue = defaultdict(list)
    for name,digest in files.items():
        path = publisher/name
        require(sha(path)==digest,'publisher file mismatch')
        variant,split = path.stem.split('_')
        for row in orjson.loads(path.read_bytes()):
            plot = ' '.join(row['plot'].split())
            if plot:
                catalogue[plot].append((variant,split,row['id'],row['title']))
    matcher = ahocorasick.Automaton()
    for plot in catalogue:
        matcher.add_word(plot,plot)
    matcher.make_automaton()
    compact = defaultdict(list)
    for plot,refs in catalogue.items():
        compact[plot.replace(' ','')].extend(refs)
    loose = ahocorasick.Automaton()
    for plot in compact:
        loose.add_word(plot,plot)
    loose.make_automaton()
    pins = {r['task']:r['blob'] for r in load(HERE/'flan-ni-tasks.json')['rows']}
    receipt = dict(publisher_files=files,tasks={})
    for number in (182,193,194):
        path, = tasks.glob(f'task{number}_*.json')
        raw = path.read_bytes()
        blob = sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        require(blob==pins[path.stem],'NI task mismatch')
        task = orjson.loads(raw)
        rows = list(task['Instances'])
        for group in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(task[group]))
        records = {}
        counts = Counter()
        methods = {}
        for row in rows:
            text = ' '.join(row['input'].split())
            refs = sorted({ref for _,plot in matcher.iter(text) for ref in catalogue[plot]})
            compact_refs = sorted({ref for _,plot in loose.iter(text.replace(' ','')) for ref in compact[plot]})
            require(set(refs)<=set(compact_refs),'compact match lost exact source')
            methods[row['id']] = 'exact' if refs and refs==compact_refs else 'whitespace-insensitive' if compact_refs else 'unresolved'
            refs = compact_refs
            records[row['id']] = refs
            counts['+'.join(sorted({ref[1] for ref in refs})) or 'unresolved'] += 1
        receipt['tasks'][path.stem] = dict(blob=blob,rows=records,methods=methods,counts=counts)
        print(path.stem,counts)
    with (HERE/'duorc-ni-plots.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
