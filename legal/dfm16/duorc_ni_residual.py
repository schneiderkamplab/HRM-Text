"""Reconcile residual NI plot edits and preserve literal deletions and publisher references."""
from collections import Counter
import difflib
import gzip
from hashlib import sha1
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha


def main(publisher,tasks):
    original = HERE/'duorc-ni-plots.json.gz'
    origins = orjson.loads(gzip.open(original).read())
    library = []
    for name,digest in origins['publisher_files'].items():
        path = publisher/name
        require(sha(path)==digest,'publisher mismatch')
        variant,split = path.stem.split('_')
        for row in orjson.loads(path.read_bytes()):
            library.append((''.join(row['plot'].split()),(variant,split,row['id'],row['title'])))
    cache = {}
    by_task = {}
    for task,info in origins['tasks'].items():
        raw = (tasks/(task+'.json')).read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI mismatch')
        data = orjson.loads(raw)
        rows = list(data['Instances'])
        for group in ('Positive Examples','Negative Examples'):
            rows.extend(dict(r,id=f'{group}/{i}') for i,r in enumerate(data[group]))
        results = {}
        for r in rows:
            if info['rows'][r['id']]:
                continue
            text = r['input'].rsplit(', Question:',1)[0] if task.startswith('task194_') else r['input']
            text = ''.join(text.split())
            if text not in cache:
                refs = []
                for plot,ref in library:
                    if not len(text)<=len(plot)<=len(text)+300:
                        continue
                    # With at most two deletions, at least one of three disjoint thirds survives intact.
                    thirds = (text[:len(text)//3],text[len(text)//3:2*len(text)//3],text[2*len(text)//3:])
                    if not any(t in plot for t in thirds):
                        continue
                    ops = difflib.SequenceMatcher(None,plot,text,autojunk=False).get_opcodes()
                    edits = [(i,j,plot[i:j]) for op,i,j,a,b in ops if op!='equal']
                    if len(edits)<=2 and all(op in ('equal','delete') for op,*_ in ops):
                        refs.append(dict(publisher=ref,deletions=edits))
                cache[text] = refs
            results[r['id']] = cache[text]
        by_task[task] = results
        print(task,Counter('+'.join(sorted({ref['publisher'][1] for ref in values})) or 'unresolved' for values in results.values()))
    receipt = dict(origins_sha256=sha(original),tasks=by_task)
    (HERE/'duorc-ni-residual-edits.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
