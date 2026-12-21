"""Find publisher QA candidates for story responses without a verified plot match."""
from collections import defaultdict, Counter
import gzip
import json
from pathlib import Path
import sys
import numpy as np
import orjson
from tokenizers import Tokenizer
from build import BACK, DATA, HERE, load, require, sha


def main(source):
    index=load(HERE/'duorc-targets.json')
    offsets=HERE/'duorc-targets.npy'
    require(sha(offsets)==index['ranges_sha256'],'plot index mismatch')
    known=set(map(int,np.load(offsets,mmap_mode='r')[:,0]))
    prior=HERE/'duorc-residual-candidates.json'
    known.update(r['start'] for r in load(prior)['matches'])
    questions=defaultdict(list)
    for filename,digest in index['files'].items():
        path=source/filename
        require(sha(path)==digest,'publisher file changed')
        variant=path.stem.split('_')[0]
        for movie in load(path):
            for qa in movie['qa']:
                for answer in set(qa['answers']):
                    key=' '.join((qa['question']+' '+answer).split())
                    questions[variant,key].append((path.stem,movie['id'],qa['id']))
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__duorc_' in line and b'_build_story_around_qa.parquet' in line:
                r=orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    counts=Counter()
    out=HERE/'duorc-residual-prompt-sources.jsonl.gz'
    with out.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for name,base in bases.items():
            folder=DATA/'tokenized_dfm11'/name
            variant=name.split('__duorc_')[1].split('_')[0]
            a,b,d=[np.load(folder/(k+'.npy')) for k in ('inst_start','resp_start','resp_len')]
            for first,start,length in zip(a,b,d):
                lo=base+int(start)
                if lo in known:continue
                counts['examined']+=1
                prompt=tok.decode(backing[base+int(first):lo].tolist(),skip_special_tokens=False)
                marker='Build a movie plot around this:'
                if marker not in prompt:continue
                tail=prompt.rsplit(marker,1)[1].strip()
                fields={' '.join(tail.splitlines()[0].split())}
                for suffix in ('???\noutput answer:<turn|>\n<|turn>model','<turn|>\n<|turn>model'):
                    if tail.endswith(suffix):fields.add(' '.join(tail.removesuffix(suffix).split()))
                hits=sorted({h for field in fields for h in questions.get((variant,field),())})
                if hits:
                    counts['matched']+=1
                    counts['unique_movie']+=len({h[1] for h in hits})==1
                    writer.write(orjson.dumps(dict(prompt_start=base+int(first),start=lo,end=lo+int(length),hits=hits))+b'\n')
    require(counts['examined']==18781,'scope mismatch')
    (HERE/'duorc-residual-prompt-sources.json').write_text(json.dumps(dict(backing=index['backing'],files=index['files'],counts=counts,records_sha256=sha(out)),indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
