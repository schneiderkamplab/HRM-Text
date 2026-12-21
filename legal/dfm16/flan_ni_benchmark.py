"""Locate author-scored NIv2 input/answer pairs in the frozen DFM16 token backing."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import re
from pathlib import Path
import sys
import tarfile

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, ROOT, load, require, sha, write_rows


def norm(text):
    return ' '.join(text.split())


def pair_matches(prompt,answer,matcher,candidates):
    hits=set()
    if not candidates:
        return hits
    for end,text in matcher.iter(prompt):
        start=end+1-len(text)
        if start and prompt[start-1].isalnum() and text[0].isalnum():
            continue
        suffix=prompt[end+1:].strip()
        if suffix and not re.fullmatch(r'(?:A|Ans|Answer|Output|Solution|Response)\s*:',suffix,re.I):
            continue
        hits.update(ident for ident,answers in candidates[text] if answer in answers)
    return hits


def main(archive,mode):
    task_register=load(HERE/'flan-ni-tasks.json')
    tasks={r['task']:r for r in task_register['rows'] if 'test' in r['splits'].values()}
    if mode in ('noncommercial','multirc'):
        with gzip.open(HERE/'flan-ni-sources.jsonl.gz') as stream:
            licenses={r['task']:r['instance_license'] for r in map(orjson.loads,stream)}
        tasks={r['task']:r for r in task_register['rows'] if len(licenses[r['task']] or [])==1 and
               (str(licenses[r['task']][0]).startswith('CC BY-NC') if mode=='noncommercial' else
                'github.com/CogComp/multirc/blob/master/LICENSE' in str(licenses[r['task']][0]))}
    sources={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'flan__niv2' in line:
                r=orjson.loads(line)
                name=r['locator']
                if name.startswith('flan__niv2'):
                    if name in sources:
                        require(sources[name]['end']==r['start'],'disjoint native shard')
                        sources[name]['end']=r['end']
                    else:
                        sources[name]=r
    tokenizer=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    records=[]
    stats=Counter()
    by_track=defaultdict(set)
    scanned=set()
    with tarfile.open(archive,mode='r|gz') as stream:
        for member in stream:
            path=Path(member.name)
            task=path.stem
            if path.parent.name!='tasks' or task not in tasks:
                continue
            raw=stream.extractfile(member).read()
            info=tasks[task]
            require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==info['blob'],'task blob mismatch')
            scored=json.loads(raw)['Instances']
            if mode=='benchmark':
                scored=scored[:100]
            candidates=defaultdict(list)
            for ex in scored:
                text=norm(ex['input'])
                if len(text)>=32:
                    candidates[text].append((ex['id'],set(map(norm,ex['output']))))
            matcher=ahocorasick.Automaton()
            for text in candidates:
                matcher.add_word(text,text)
            matcher.make_automaton()
            for variant in info['tokens_by_variant']:
                name=f'{variant}__{task}.parquet'
                r=sources[name]
                folder=DATA/'tokenized_dfm11'/name
                a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
                raw_file=pq.ParquetFile(ROOT/r['source_file'])
                require(raw_file.metadata.num_rows==len(a) and a[0]==0 and c[-1]+d[-1]==r['end']-r['start'] and
                        np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native row index mismatch')
                i=0
                for batch in raw_file.iter_batches(batch_size=512,columns=['instruction','response']):
                    for row in batch.to_pylist():
                        prompt=norm(row['instruction'])
                        answer=norm(row['response'])
                        hits=pair_matches(prompt,answer,matcher,candidates)
                        if len(hits)==1:
                            start=r['start']+int(a[i])
                            target=r['start']+int(c[i])
                            stop=target+int(d[i])
                            user=tokenizer.decode(backing[start:target].tolist(),False)
                            assistant=tokenizer.decode(backing[target:stop].tolist(),False)
                            native_prompt=norm(user.removesuffix('<turn|>\n<|turn>model\n'))
                            native_answer=norm(assistant.rstrip().removesuffix('<turn|>'))
                            if pair_matches(native_prompt,native_answer,matcher,candidates)==hits:
                                ident,=hits
                                records.append(dict(start=start,end=stop,task=task,example=ident,row=i,locator=name))
                                for track,split in info['splits'].items():
                                    if mode=='benchmark' and split=='test':
                                        by_track[track].add((task,ident))
                            else:
                                stats['unverified_native_candidates']+=1
                        i+=1
                stats['scanned_rows']+=i
            scanned.add(task)
    require(scanned==set(tasks),'missing held-out tasks')
    out=HERE/f'flan-ni-{mode}.jsonl.gz'
    write_rows(out,sorted(records,key=lambda r:r['start']))
    print(json.dumps(dict(mode=mode,backing=task_register['backing'],task_receipt_sha256=sha(HERE/'flan-ni-tasks.json'),
                          records_sha256=sha(out),tested_tasks=len(scanned),counts=stats,matched_occurrences=len(records),
                          matched_tokens=sum(r['end']-r['start'] for r in records),
                          distinct_scored_examples={k:len(v) for k,v in by_track.items()}),indent=2))


if __name__=='__main__':
    mode=sys.argv[2] if len(sys.argv)>2 else 'benchmark'
    require(mode in ('noncommercial','benchmark','multirc'),'unknown review')
    main(Path(sys.argv[1]),mode)
