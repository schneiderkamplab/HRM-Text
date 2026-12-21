"""Verify WikiHop few-shot row boundaries and rendered answers independently."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys
import tarfile

from jinja2 import Environment, StrictUndefined
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer
import yaml

from build import BACK, DATA, HERE, load, require, sha


def answer_lines(segment,question):
    # Keep line boundaries after the question so candidate lists cannot count as answers.
    lines=[' '.join(line.split()) for line in segment.splitlines() if line.strip()]
    normalized=' '.join(lines)
    pos=normalized.rfind(question)
    if pos<0:
        return []
    end=pos+len(question)
    out=[]
    for line in lines:
        if end<len(line):
            out.append(line[max(end,0):].strip())
        end-=len(line)+1
    return out


def main(cache,archive):
    index=HERE/'wikihop-few-shot.jsonl.gz'
    receipt=load(HERE/'wikihop-few-shot.json')
    require(sha(index)==receipt['records_sha256'],'few-shot assignments changed')
    records={}
    for spec in load(HERE/'wikihop-source.json')['shards']:
        split=spec['path'].split('/')[1]
        path=cache/(split+'.parquet')
        require(sha(path)==spec['sha256'],'publisher split changed')
        for batch in pq.ParquetFile(path).iter_batches(columns=['id','question','answer','candidates']):
            for r in batch.to_pylist():
                records[split,r['id']]=r
    meta=load(HERE/'flan-t0-templates.json')
    require(sha(archive)==meta['promptsource_archive_sha256'],'template snapshot mismatch')
    configs={v['config']:v['template_candidates'][0] for v in meta['rows'] if v['config'].startswith('wiki_hop_original_')}
    with tarfile.open(archive) as package:
        member=next(m for m in package if m.name.endswith('/'+next(iter(configs.values()))['template_file']))
        tasks=yaml.load(package.extractfile(member),Loader=yaml.BaseLoader)['templates']
    env=Environment(undefined=StrictUndefined)
    bases={}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if b'__wiki_hop_original_' in line:
            r=orjson.loads(line)
            if r['locator'] in receipt['variants']:
                bases.setdefault(r['locator'],r['start'])
    require(len(bases)==18,'variant count mismatch')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    issues=[]
    totals=Counter()
    with gzip.open(index) as stream:
        assigned=map(orjson.loads,stream)
        for name,base in sorted(bases.items()):
            config=name.split('__',2)[-1].removesuffix('.parquet')
            task=env.from_string(tasks[configs[config]['uuid']]['jinja'].split('{% endfor %}',1)[1])
            folder=DATA/'tokenized_dfm11'/name
            starts,resps,lens=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
            require(len(starts)==receipt['variants'][name]['scanned'],'scanned row mismatch')
            for pos in range(0,len(starts),256):
                batch=[]
                for i in range(pos,min(pos+256,len(starts))):
                    a,b,c,hits=next(assigned)
                    require(a==base+int(starts[i]) and b==base+int(resps[i]) and c==b+int(lens[i]),'boundary mismatch')
                    batch.append((i,a,b,c,hits))
                prompts=tok.decode_batch([backing[a:b].tolist() for i,a,b,c,h in batch],skip_special_tokens=False)
                answers=tok.decode_batch([backing[b:c].tolist() for i,a,b,c,h in batch],skip_special_tokens=False)
                for (i,a,b,c,hits),prompt,answer in zip(batch,prompts,answers,strict=True):
                    sections=re.split(r'Information:\s+-\s+',prompt)[1:]
                    require(len(sections)==len(hits),'section count mismatch')
                    totals['rows']+=1
                    totals['tokens']+=c-a
                    for j,(section,group) in enumerate(zip(sections,hits,strict=True)):
                        role='active' if j==len(hits)-1 else 'demo'
                        valid=[]
                        for split,pid,mode,prior in group:
                            r=records[split,pid]
                            rendered=task.render(question=r['question'],answer=r['answer'],answer_choices=r['candidates'])
                            q,y=[' '.join(part.split()) for part in rendered.rsplit('|||',1)]
                            if role=='active':
                                require(answer.rstrip().endswith('<turn|>'),'answer framing mismatch')
                                lines=answer.rstrip().removesuffix('<turn|>').splitlines()
                            else:
                                lines=answer_lines(section,q)
                            empty_response = role=='active' and not y and not answer.rstrip().removesuffix('<turn|>').strip()
                            if empty_response or any(re.sub(r'^(?:A|Answer|Ans|output answer|output|\[A\]):\s*','',' '.join(line.split()),flags=re.I)==y for line in lines):
                                valid.append([split,pid])
                        status='+'.join(sorted({x[0] for x in valid})) or 'unresolved'
                        totals[role+'_'+status]+=1
                        if status!='train' or len(valid)!=1:
                            issues.append([name,i,a,b,c,j,group,valid])
                    if not sections:
                        issues.append([name,i,a,b,c,None,[],[]])
        require(next(assigned,None) is None,'unjoined source index')
    (HERE/'wikihop-few-shot-coverage.json').write_text(json.dumps(dict(records_sha256=sha(index),counts=totals,issues=issues))+'\n')
    print(totals,len(issues))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
