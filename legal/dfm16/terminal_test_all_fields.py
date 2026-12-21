"""Look for complete SWE-bench test statements anywhere in stored SWE prompts or responses."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(directory,verified):
    spec=next(r for r in load(HERE/'terminal-swe-source-matches.json')['publisher_files'] if r['name'].startswith('SWE-bench_test-'))
    p=directory/spec['name']
    require(sha(p)==spec['sha256'] and sha(verified)=='a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd','publisher revision mismatch')
    def statements(path):
        return {r['instance_id']:' '.join(r['problem_statement'].split()) for r in
                pq.read_table(path,columns=['instance_id','problem_statement']).to_pylist()}
    tasks=statements(p)
    subset=statements(verified)
    require(all(tasks.get(k)==v for k,v in subset.items()),'Verified is not a verbatim test subset')
    texts=defaultdict(list)
    for k,v in tasks.items():
        texts[v].append(k)
    matcher=ahocorasick.Automaton()
    for text,ids in texts.items():
        matcher.add_word(text,ids)
    matcher.make_automaton()
    locator='nemotron_terminal_corpus_native__dataset_adapters__swe.parquet'
    family=load(HERE/'terminal-family-epochs.json')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out=HERE/'terminal-swe-test-all-fields.jsonl.gz'
    coverage={}
    with out.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for copy,path in [('original',DATA/'tokenized_dfm11'),('repair',DATA/'dfm15/native-reasoning-v2/tokenized')]:
            base,end=family['shards'][locator+(':native' if copy=='repair' else '')]
            folder=path/locator
            counts=Counter()
            for field in ('inst','resp'):
                a,b=[np.load(folder/(field+'_'+key+'.npy'),mmap_mode='r') for key in ('start','len')]
                for i in range(0,len(a),64):
                    spans=[(base+int(lo),base+int(lo+n)) for lo,n in zip(a[i:i+64],b[i:i+64])]
                    seq=[backing[lo:hi].tolist() for lo,hi in spans]
                    for j,text in enumerate(tok.decode_batch(seq,skip_special_tokens=False)):
                        counts[field+'_fields']+=1
                        lo,hi=spans[j]
                        counts[field+'_tokens']+=hi-lo
                        hits=sorted({k for _,ids in matcher.iter(' '.join(text.split())) for k in ids})
                        if hits:
                            counts[field+'_matches']+=1
                            counts[field+'_verified']+=bool(set(hits)&subset.keys())
                            writer.write(orjson.dumps(dict(copy=copy,row=i+j,field=field,start=lo,end=hi,ids=hits))+b'\n')
            require(counts['inst_tokens']+counts['resp_tokens']==end-base,'incomplete stored-token coverage')
            coverage[copy]=counts
    print(json.dumps(dict(backing=family['backing'],publisher=spec,test_ids=len(tasks),verified_ids=len(subset),
                          verified_sha256=sha(verified),counts=coverage,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
