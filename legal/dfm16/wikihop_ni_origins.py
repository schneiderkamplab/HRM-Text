"""Reproduce the Natural Instructions WikiHop task from both source splits."""
from collections import Counter,defaultdict
import gzip
import hashlib
from pathlib import Path

import orjson
import pyarrow.parquet as pq

from build import HERE,load,require,sha


def pair_key(prompt,answer):
    return hashlib.sha256(orjson.dumps([prompt,answer])).digest()


def main():
    task = 'task1296_wiki_hop_question_answering'
    registry = HERE/'flan-ni-tasks.json'
    meta, = [r for r in load(registry)['rows'] if r['task']==task]
    raw = Path('/var/tmp/dfm16-task1296.json').read_bytes()
    require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==meta['blob'],'NI input changed')
    examples = orjson.loads(raw)['Instances']
    wanted = {pair_key(e['input'],e['output']):[] for e in examples}
    source = HERE/'wikihop-source.json'
    for m in load(source)['shards']:
        split = m['path'].split('/')[1]
        path = Path('/var/tmp/dfm16-wikihop')/(split+'.parquet')
        require(sha(path)==m['sha256'],'publisher split changed')
        for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
            for r in batch.to_pylist():
                relation,_,subject = r['question'].partition(' ')
                options = ' '.join('('+chr(65+i)+') '+value for i,value in enumerate(r['candidates']))
                prompt = 'Context: '+', '.join(r['supports'])+', Subject: '+subject+', Relation: '+relation+', Options: '+options
                key = pair_key(prompt,[r['answer']])
                if key in wanted:
                    wanted[key].append([split,r['id']])
    counts = Counter()
    refs = {}
    for e in examples:
        hits = wanted[pair_key(e['input'],e['output'])]
        refs[e['id']] = hits
        counts['+'.join(sorted({s for s,_ in hits})) or 'unresolved'] += 1
    dst = HERE/'wikihop-ni-origins.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(task=task,task_blob=meta['blob'],registry_sha256=sha(registry),source_sha256=sha(source),
                                      counts=counts,references=refs)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main()
