"""Verify held-out WikiHop inputs against all original prompts, independent of the answer."""
from collections import Counter,defaultdict
import gzip
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK,HERE,load,require,sha
from flan_ni_benchmark import norm
from miromind_query_origins import read


def main():
    name = 'wikihop-ni-physical.json.gz'
    native = read(name)
    origins = read('wikihop-ni-origins.json.gz')
    require(native['source_sha256']==sha(HERE/'wikihop-ni-origins.json.gz'),'source register changed')
    examples = orjson.loads(Path('/var/tmp/dfm16-task1296.json').read_bytes())['Instances']
    questions = {e['id']:norm(e['input']) for e in examples}
    wanted = {questions[i] for i,hits in origins['references'].items() if any(s=='validation' for s,_ in hits)}
    refs = defaultdict(list)
    for m in load(HERE/'wikihop-source.json')['shards']:
        split = m['path'].split('/')[1]
        path = Path('/var/tmp/dfm16-wikihop')/(split+'.parquet')
        require(sha(path)==m['sha256'],'original split changed')
        for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
            for r in batch.to_pylist():
                rel,_,sub = r['question'].partition(' ')
                opt = ' '.join(f'({chr(65+i)}) {v}' for i,v in enumerate(r['candidates']))
                text = norm('Context: '+', '.join(r['supports'])+', Subject: '+sub+', Relation: '+rel+', Options: '+opt)
                if text in wanted:
                    refs[text].append([split,r['id']])
    require(refs.keys()==wanted,'incomplete held-out comparison')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    ranges = []
    counts = Counter()
    for r in native['records']:
        if not r['validation_only_input']:
            continue
        a,b,c = r['bounds']
        prompt = norm(tok.decode(backing[a:b].tolist(),skip_special_tokens=False))
        matches = []
        for lo,hi,ids,_ in r['hits']:
            q = prompt[lo:hi]
            require(all(questions[i]==q for i in ids),'prompt offset or instance identity changed')
            matches.extend((lo,hi,ident) for split,ident in refs.get(q,[]) if
                           split=='validation' and all(s=='validation' for s,_ in refs[q]))
        if matches:
            ranges.append(dict(locator=r['locator'],row=r['row'],start=a,end=c,matches=matches))
            counts[r['locator']] += 1
    dst = HERE/'wikihop-ni-validation-ranges.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=native['backing'],physical_sha256=sha(HERE/name),counts=counts,
                                     input_cross_split=sum(len({s for s,_ in v})>1 for v in refs.values()),ranges=ranges)))
    tmp.replace(dst)
    print(counts,sum(r['end']-r['start'] for r in ranges))


if __name__=='__main__':
    main()
