"""Locate literal held-out Gigaword first sentences in retained NI instructions."""
from collections import defaultdict
import gzip
import hashlib
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(cache):
    evidence = HERE/'gigaword-ni-article-origins.json.gz'
    origins = orjson.loads(gzip.open(evidence).read())['instances']
    definitions = load(HERE/'gigaword-ni-definitions.json')
    scope = load(HERE/'flan-gigaword-scope.json')
    prior = HERE/'flan-gigaword-heldout.json.gz'
    covered = {(r[0],r[1]) for r in orjson.loads(gzip.open(prior).read())['rows']}
    sentences = defaultdict(set)
    for task,meta in definitions.items():
        raw = (cache/('dfm16-'+task+'.json')).read_bytes()
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==meta['blob'],'NI source mismatch')
        for instance in orjson.loads(raw)['Instances']:
            refs = origins[instance['id']]['article']
            text = instance['input']
            if task.startswith('task289'):
                text = text.removeprefix('Article: ').rpartition(' Title: ')[0]
            if len(text)>=40:
                sentences[text].update((split,i) for split,i in refs if split in ('dev','test'))
    automaton = ahocorasick.Automaton()
    for sentence,refs in sentences.items():
        if refs:
            automaton.add_word(sentence,sorted(refs))
    automaton.make_automaton()
    rows=[]
    for loc,(base,end) in scope['extents'].items():
        if not loc.startswith('flan__niv2'):
            continue
        path = DATA/'downloads/datasets/sapient_cleaned/data_clustered/flan'/loc.removeprefix('flan__')
        starts = np.load(DATA/'tokenized_dfm11'/loc/'inst_start.npy',mmap_mode='r')
        k=0
        for batch in pq.ParquetFile(path).iter_batches(columns=['instruction']):
            for prompt in batch.column(0).to_pylist():
                hits = sorted({ref for _,refs in automaton.iter(prompt) for ref in refs})
                if hits:
                    rows.append([loc,k,base+int(starts[k]),base+int(starts[k+1]) if k+1<len(starts) else end,hits,(loc,k) in covered])
                k+=1
        require(k==len(starts),'native row count differs')
    with gzip.open(HERE/'gigaword-ni-heldout-input-ranges.json.gz','wb') as stream:
        stream.write(orjson.dumps(dict(origins_sha256=sha(evidence),prior_sha256=sha(prior),rows=rows)))
    for subset in (rows,[r for r in rows if not r[-1]]):
        print(len(subset),sum(r[3]-r[2] for r in subset))


if __name__=='__main__':
    main(Path(sys.argv[1]))
