"""Recompute the expected empty output for deterministic NI list and vowel tasks."""
from collections import Counter, defaultdict
from hashlib import sha1
from pathlib import Path
import ast
import json
import tarfile

import orjson

from build import HERE,load,require,sha
from miromind_query_origins import read


def main():
    source = 'flan-ni-empty-answers.json.gz'
    native = read(source)
    tasks = defaultdict(list)
    for r in native['examples']:
        if r['task'].partition('_')[0] in ('task365','task488','task497'):
            tasks[r['task']].append(r)
    register = {r['task']:r for r in load(HERE/'flan-ni-tasks.json')['rows']}
    counts = Counter()
    exceptions = []
    with tarfile.open('/var/tmp/dfm16-ni-55a3656.tar.gz',mode='r|gz') as f:
        for member in f:
            p = Path(member.name)
            if p.parent.name!='tasks' or p.stem not in tasks:
                continue
            raw = f.extractfile(member).read()
            require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==register[p.stem]['blob'],'task source changed')
            values = {ex['id']:ex['input'] for ex in json.loads(raw)['Instances']}
            for r in tasks[p.stem]:
                require(r['source_ids'],'missing upstream ID')
                for i in r['source_ids']:
                    text = values[i]
                    if p.stem.startswith('task365_'):
                        empty = all(ch.lower() in 'aeiou' for ch in text)
                    else:
                        items = ast.literal_eval(text)
                        require(isinstance(items,list) and all(isinstance(s,str) for s in items),'unexpected list input')
                        test = str.isalpha if p.stem.startswith('task488_') else str.isdecimal
                        empty = not any(test(s) for s in items)
                    if not empty:
                        exceptions.append([r['locator'],r['row'],i])
                counts[p.stem] += 1
    require(sum(counts.values())==sum(map(len,tasks.values())),'missing deterministic task')
    out = dict(source_sha256=sha(HERE/source),counts=counts,exceptions=exceptions)
    (HERE/'flan-ni-empty-transforms.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(sum(counts.values()),len(exceptions))


if __name__=='__main__':
    main()
