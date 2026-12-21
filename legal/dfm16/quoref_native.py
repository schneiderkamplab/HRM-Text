"""Reconcile native zero-shot Quoref tasks and answers to the publisher archive."""
from collections import Counter, defaultdict
import gzip
import json
import re
from pathlib import Path
import sys
import tarfile
import zipfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer
import yaml

from build import BACK, DATA, HERE, load, require, sha


def norm(text):
    return ' '.join(text.split())


def main(archive,templates,strict=False,few=False):
    source=HERE/'quoref-source.json'
    require(sha(archive)==load(source)['archive_sha256'],'Quoref archive changed')
    candidates=defaultdict(list)
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev'):
            for article in orjson.loads(package.read(f'quoref-train-dev-v0.1/quoref-{split}-v0.1.json'))['data']:
                for para in article['paragraphs']:
                    context=norm(para['context'])
                    candidates[context[:48]].append((context,split,para['context_id'],article['title'],para['qas']))
    matcher=ahocorasick.Automaton()
    for prefix,entries in candidates.items():
        matcher.add_word(prefix,(len(prefix),entries))
    matcher.make_automaton()
    register=load(HERE/'flan-t0-templates.json')
    require(sha(templates)==register['promptsource_archive_sha256'],'template archive changed')
    configs={v['config']:v['template_candidates'][0] for v in register['rows'] if v['config'].startswith('quoref_')}
    with tarfile.open(templates) as package:
        member=next(m for m in package if m.name.endswith('/'+next(iter(configs.values()))['template_file']))
        tasks=yaml.load(package.extractfile(member),Loader=yaml.BaseLoader)['templates']
    bases={}
    for line in gzip.open(HERE/'inventory/ranges.jsonl.gz'):
        if b'__quoref_' in line:
            r=orjson.loads(line)
            if r['locator'].startswith('flan__t0_fs' if few else 'flan__t0_zs'):
                lo,hi=bases.get(r['locator'],(r['start'],r['start']))
                require(hi==r['start'],'disjoint native source')
                bases[r['locator']]=(lo,r['end'])
    require(len(bases)==22,'missing zero-shot variants')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    results={}
    stem='quoref-zero-shot-strict' if strict else 'quoref-zero-shot'
    if few:
        stem='quoref-few-shot'
    target=HERE/(stem+'.jsonl.gz')
    temp=target.with_suffix('.partial')
    with temp.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for name,(lo,hi) in sorted(bases.items()):
            config=name.split('__',2)[-1].removesuffix('.parquet')
            task,output=tasks[configs[config]['uuid']]['jinja'].split('|||')
            title_task=output.strip()=='{{title}}'
            folder=DATA/'tokenized_dfm11'/name
            a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
            require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
            counts=Counter(scanned=len(a))
            for pos in range(0,len(a),256):
                rows=range(pos,min(pos+256,len(a)))
                prompts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i])].tolist() for i in rows],skip_special_tokens=False)
                answers=tok.decode_batch([backing[lo+int(c[i]):lo+int(c[i]+d[i])].tolist() for i in rows],skip_special_tokens=False)
                for i,text,answer in zip(rows,prompts,answers,strict=True):
                    prompt=norm(text)
                    if not answer.rstrip().endswith('<turn|>'):
                        continue
                    response=norm(answer.rstrip().removesuffix('<turn|>'))
                    if few:
                        template=norm(task)
                        literal=max((part.strip() for part in re.split(r'{{(?:question|context)}}',template)),key=len)
                        marks=[m.start() for m in re.finditer(re.escape(literal),prompt)]
                        groups={m:set() for m in marks}
                        for end,(length,entries) in matcher.iter(prompt):
                            start=end-length+1
                            for context,split,cid,title,questions in entries:
                                views=[]
                                if prompt.startswith(context,start):
                                    views.append((context,'complete'))
                                stop=prompt.find('...',start+100)
                                while stop>=0 and stop-start<len(context):
                                    if context.startswith(prompt[start:stop].rstrip()):
                                        views.append((prompt[start:stop+3],'prefix'))
                                    stop=prompt.find('...',stop+1)
                                for visible,mode in views:
                                    pairs=[(None,'',[norm(title)])] if title_task else [
                                        (q['id'],norm(q['question']),[norm(v['text']) for v in q['answers']]) for q in questions]
                                    for qid,question,ys in pairs:
                                        left,right=template.replace('{{question}}',question).split('{{context}}',1)
                                        lo_task=start-len(left)
                                        if lo_task<0 or not prompt.startswith(left+visible+right,lo_task):
                                            continue
                                        finish=start+len(visible)+len(right)
                                        positions=[m for m in marks if lo_task<=m<finish]
                                        if len(positions)!=1:
                                            continue
                                        mark=positions[0]
                                        tail=prompt[finish:]
                                        if mark==marks[-1]:
                                            # No unconsumed article text is allowed between the task and model turn.
                                            framing=tail.split('<turn|>',1)[0].strip()
                                            if len(framing)>80:
                                                continue
                                            field=response
                                        else:
                                            field=tail.strip()
                                        field=re.sub(r'^(?:[+*=.?#_()\-]+\s*)?(?:(?:the answer is|the answer to this question is|output answer|output|answer|ans|a|\[a\])\s*:\s*)?', '',field,flags=re.I)
                                        if any(y and (field==y or field.startswith(y+' ')) for y in ys):
                                            groups[mark].add((split,cid,qid,mode))
                        refs=[sorted(groups[m]) for m in marks]
                        counts['tasks']+=len(refs)
                        counts['matched_tasks']+=sum(bool(g) for g in refs)
                        if refs and all(refs):
                            counts['fully_matched_examples']+=1
                            counts['fully_matched_tokens']+=int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),refs])+b'\n')
                        continue
                    hits=set()
                    for end,(length,entries) in matcher.iter(prompt):
                        start=end-length+1
                        for context,split,cid,title,questions in entries:
                            if strict:
                                views=[]
                                if prompt.startswith(context,start):
                                    views.append((context,'complete'))
                                stop=prompt.find('...',start+100)
                                while stop>=0 and stop-start<len(context):
                                    if context.startswith(prompt[start:stop].rstrip()):
                                        views.append((prompt[start:stop+3],'prefix'))
                                    stop=prompt.find('...',stop+1)
                                for visible,mode in views:
                                    frame=norm(task.replace('{{context}}',visible))
                                    pairs=[(None,frame)] if title_task and response==norm(title) else []
                                    if not title_task:
                                        pairs=[(q['id'],frame.replace('{{question}}',norm(q['question']))) for q in questions
                                               if any(response==norm(v['text']) for v in q['answers'])]
                                    for qid,rendered in pairs:
                                        if rendered not in prompt:
                                            continue
                                        tail=prompt.rsplit(rendered,1)[1]
                                        if tail not in {v+'<turn|> <|turn>model' for v in (
                                                '', ' Answer:', ' A:', ' The answer is:', ' The answer to this question is:')}:
                                            continue
                                        hits.add((split,cid,qid,mode))
                                continue
                            if prompt.startswith(context,start):
                                visible=context
                                mode='complete'
                            else:
                                stop=prompt.find('...',start+100)
                                while stop>=0 and stop-start<len(context) and not context.startswith(prompt[start:stop].rstrip()):
                                    stop=prompt.find('...',stop+1)
                                if stop<0 or stop-start>=len(context):
                                    continue
                                visible=prompt[start:stop+3]
                                mode='prefix'
                            frame=norm(task.replace('{{context}}',visible))
                            if title_task:
                                if response==norm(title) and frame in prompt:
                                    hits.add((split,cid,None,mode))
                            else:
                                for q in questions:
                                    if frame.replace('{{question}}',norm(q['question'])) in prompt and any(
                                            response==norm(v['text']) for v in q['answers']):
                                        hits.add((split,cid,q['id'],mode))
                    if hits:
                        key='+'.join(sorted({x[0] for x in hits}))
                        counts[key+'_rows']+=1
                        counts[key+'_tokens']+=int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),sorted(hits)])+b'\n')
            results[name]=counts
    temp.replace(target)
    receipt=dict(source_sha256=sha(source),records_sha256=sha(target),template_register_sha256=sha(HERE/'flan-t0-templates.json'),
                 backing=load(HERE/'backing.json')['digest'],variants=results)
    (HERE/(stem+'.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    print(results)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:3]),strict='--strict' in sys.argv[3:],few='--few-shot' in sys.argv[3:])
