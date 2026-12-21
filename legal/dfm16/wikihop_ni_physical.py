"""Find complete source-linked WikiHop task inputs in retained prompts, including demonstrations."""
from collections import Counter,defaultdict
import gzip
import hashlib
from pathlib import Path
import re

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK,DATA,HERE,load,require,sha
from flan_ni_benchmark import norm
from miromind_query_origins import read


def main():
    name = 'wikihop-ni-origins.json.gz'
    native = read(name)
    raw = Path('/var/tmp/dfm16-task1296.json').read_bytes()
    require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==native['task_blob'],'NI source changed')
    sources = defaultdict(list)
    for e in orjson.loads(raw)['Instances']:
        require(native['references'][e['id']],'missing WikiHop original')
        sources[norm(e['input'])].append([e['id'],e['output']])
    ac = ahocorasick.Automaton()
    for q,refs in sources.items():
        ac.add_word(q,(len(q),refs))
    ac.make_automaton()
    bounds = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as stream:
        for line in stream:
            if b'__task1296_wiki_hop_question_answering' in line:
                r = orjson.loads(line)
                lo,hi = bounds.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'disjoint task shard')
                bounds[r['locator']] = lo,r['end']
    require(len(bounds)==3,'incomplete locator set')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summary = Counter()
    for loc,(base,end) in bounds.items():
        root = DATA/'tokenized_dfm11'/loc
        a,b,c,d = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]) and a[0]==0 and end-base==c[-1]+d[-1],'native index mismatch')
        for i,(lo,mid,hi) in enumerate(zip(a,c,c+d,strict=True)):
            lo,mid,hi = (base+int(pos) for pos in (lo,mid,hi))
            prompt = norm(tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False))
            answer = tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False).removesuffix('<turn|>\n')
            hits = []
            has_heldout = False
            for last,(n,refs) in ac.iter(prompt):
                start,stop = last+1-n,last+1
                require(sources[prompt[start:stop]]==refs,'source input mismatch')
                ids = [ident for ident,answers in refs]
                splits = {split for ident in ids for split,_ in native['references'][ident]}
                # A cross-split duplicate needs separate adjudication.
                has_heldout |= splits=={'validation'}
                answer_match = [ident for ident,answers in refs if any(norm(line)==norm(v) for line in answer.splitlines() for v in answers)]
                hits.append([start,stop,ids,answer_match])
            records.append(dict(locator=loc,row=i,bounds=[lo,mid,hi],hits=hits,validation_only_input=has_heldout))
            summary.update(examples=1,matched=bool(hits),validation_examples=has_heldout,
                           validation_tokens=(hi-lo)*has_heldout)
    dst = HERE/'wikihop-ni-physical.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/name),
                                      summary=summary,records=records)))
    tmp.replace(dst)
    print(summary)


if __name__=='__main__':
    main()
