"""Verify what FLAN's answer templates request for framing-only generation examples."""
import ast
from collections import Counter
import gzip
import hashlib
from pathlib import Path
from string import Formatter

import numpy as np
import orjson

from build import BACK,HERE,load,require,sha
from miromind_query_origins import read


def main():
    src = Path('/var/tmp/dfm16-flan-templates/flan_v2_templates.py')
    raw = src.read_bytes()
    blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    require(blob=='c6c1c0e312bc62734a490084cf54ce01229d3a45','FLAN templates changed')
    tasks = {'newsroom_1.0.0':'newsroom','samsum_1.0.0':'samsum','huggingface_xsum':'xsum',
             'gem_wiki_lingua_english_en_1.1.0':'wiki_lingua_english_en'}
    formats = {}
    for node in ast.parse(raw).body:
        if not isinstance(node,ast.Assign) or not isinstance(node.value,ast.Dict):
            continue
        name = node.targets[0].id
        if name not in ('PATTERNS','FEWSHOT_PATTERNS'):
            continue
        for key,vals in zip(node.value.keys,node.value.values,strict=True):
            if key.value not in tasks.values():
                continue
            fields = set()
            for item in vals.elts:
                target = item.elts[1] if isinstance(item,ast.Tuple) else next(i.value for i in item.keywords if i.arg=='targets')
                fmt = ast.literal_eval(target)
                found = {f for _,f,_,_ in Formatter().parse(fmt) if f is not None}
                require(found and found<={'summary','dialogue','title','text','source','target'},'unknown template field')
                fields.update(found)
            formats[key.value,name] = sorted(fields)
    source = 'flan-empty-responses.json.gz'
    native = read(source)
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    counts = Counter()
    for r in native['examples']:
        if '__flan_' not in r['locator']:
            continue
        _,variant,filename = r['locator'].split('__')
        name = tasks[Path(filename).stem]
        pool = 'FEWSHOT_PATTERNS' if '_fs' in variant else 'PATTERNS'
        fields = formats[name,pool]
        a,b,c = r['bounds']
        require(a<b<c and backing[b:c].tolist()==native['framing'],'invalid framing')
        records.append(dict(**r,task=name,template_family=pool,possible_target_fields=fields))
        counts[name] += 1
    dst = HERE/'flan-empty-generation.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=native['backing'],source_sha256=sha(HERE/source),template_blob=blob,
                 template_url='https://github.com/google-research/FLAN/blob/e9e4ec6e2701182c7a91af176f705310da541277/flan/v2/templates.py',
                 counts=counts,examples=records)))
    tmp.replace(dst)
    print(counts,sum(r['bounds'][2]-r['bounds'][0] for r in records))


if __name__=='__main__':
    main()
