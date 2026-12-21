"""Locate the Social IQa cross-split input and version-disputed training contexts."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import tarfile

import ahocorasick
import numpy as np
from tokenizers import Tokenizer
from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    source = load(HERE/'socialiqa-source.json')
    require(sha(archive)==source['author_archives']['socialIQa_v1.4']['sha256'],'archive changed')
    ids = {i for i,_ in source['expanded_train_differences_by_zero_based_row']}
    ids.update(r['index'] for r in source['shared_training_test_context_rows'] if r['split']=='trn')
    with tarfile.open(archive) as z:
        rows = list(map(json.loads,z.extractfile('socialIQa_v1.4_trn.jsonl')))
    matcher = ahocorasick.Automaton()
    for i in sorted(ids):
        matcher.add_word(' '.join(rows[i]['context'].split()),i)
    require(len(matcher)==len(ids),'flagged contexts collide')
    matcher.make_automaton()
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__social_i_qa_' in line:
                r=json.loads(line)
                lo,end=bases.get(r['locator'],(r['start'],r['start']))
                require(end==r['start'],'disjoint locator')
                bases[r['locator']]=lo,r['end']
    require(sum(hi-lo for lo,hi in bases.values())==146368703,'token total changed')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out=[]
    counts=Counter()
    for name,(lo,hi) in sorted(bases.items()):
        root=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        counts['examples']+=len(a)
        for pos in range(0,len(a),256):
            indices=range(pos,min(pos+256,len(a)))
            texts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i]+d[i])].tolist() for i in indices],skip_special_tokens=False)
            for i,text in zip(indices,texts,strict=True):
                flagged=[j for _,j in matcher.iter(' '.join(text.split()))]
                if flagged:
                    out.append([name,i,lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),flagged])
    (HERE/'socialiqa-flagged-contexts.json').write_text(json.dumps(dict(archive_sha256=sha(archive),counts=counts,rows=out))+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]))
