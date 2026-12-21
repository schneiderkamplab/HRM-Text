"""Find complete Social IQa contexts across all retained native examples."""
from collections import Counter, defaultdict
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
    contexts = defaultdict(set)
    with tarfile.open(archive) as z:
        for split in ('trn','dev','tst'):
            for r in map(json.loads,z.extractfile(f'socialIQa_v1.4_{split}.jsonl')):
                contexts[' '.join(r['context'].split())].add(split)
    matcher = ahocorasick.Automaton()
    for context,splits in contexts.items():
        matcher.add_word(context,(len(context),sorted(splits)))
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
    counts=Counter()
    exceptions=[]
    for name,(lo,hi) in sorted(bases.items()):
        root=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        for pos in range(0,len(a),256):
            indices=range(pos,min(pos+256,len(a)))
            texts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i]+d[i])].tolist() for i in indices],skip_special_tokens=False)
            for i,text in zip(indices,texts,strict=True):
                normalized=' '.join(text.split())
                hits=[(end-length+1,end+1,splits) for end,(length,splits) in matcher.iter(normalized)]
                groups=sorted({s for _,_,splits in hits for s in splits})
                counts['+'.join(groups) or 'unresolved']+=1
                if groups!=['trn']:
                    exceptions.append([name,i,lo+int(a[i]),lo+int(c[i]+d[i]),hits])
    require(sum(counts.values())==843112,'example total changed')
    (HERE/'socialiqa-native-split-coverage.json').write_text(json.dumps(dict(archive_sha256=sha(archive),counts=counts,exceptions=exceptions))+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
