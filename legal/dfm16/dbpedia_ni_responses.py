"""Reconcile stored active NI responses to the pinned instance identified at the end of the prompt."""
from collections import Counter
import gzip
from hashlib import sha1
from pathlib import Path
import sys

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha


def main(tasks):
    src = HERE/'dbpedia-ni-sources.json.gz'
    coverage = load(HERE/'dbpedia-ni-physical-inputs.json')
    physical = HERE/'dbpedia-ni-input-origins.json.gz'
    require(coverage['hits_sha256']==sha(physical) and coverage['origins_sha256']==sha(src),'input evidence changed')
    origins = orjson.loads(gzip.open(src).read())['tasks']
    scans = orjson.loads(gzip.open(physical).read())
    answers = {}
    for name,info in origins.items():
        raw = (tasks/(name+'.json')).read_bytes()
        require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==info['blob'],'NI blob mismatch')
        for r in orjson.loads(raw)['Instances']:
            answers[r['id']] = set(r['output'])
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    results = {}
    residual = []
    for loc,rows in scans['locators'].items():
        counts = Counter()
        for start,mid,end,hits in rows:
            _,_,ids = max(hits,key=lambda h:(h[1],-h[0]))
            candidates = {out.strip() for key in ids for out in answers.get(key,())}
            answer = tok.decode(backing[mid:end].tolist(),False).removesuffix('<turn|>\n').strip()
            for prefix in ('Output: ','Solution: ','Answer: '):
                answer = answer.removeprefix(prefix)
            answer = answer.removesuffix('\n****').strip()
            if answer not in candidates:
                residual.append(dict(locator=loc,start=start,end=end,answer=answer,ids=ids))
            counts.update(rows=1,matched=answer in candidates,tokens=end-start)
        results[loc] = counts
    receipt = dict(backing=scans['backing'],physical_sha256=sha(physical),locators=results,residual=residual)
    (HERE/'dbpedia-ni-response-check.json').write_bytes(orjson.dumps(receipt,option=orjson.OPT_INDENT_2)+b'\n')
    print(sum(results.values(),Counter()))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
