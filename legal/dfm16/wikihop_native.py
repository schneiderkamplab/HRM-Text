"""Reconcile zero-shot WikiHop prompts against pinned publisher and PromptSource records."""
from collections import Counter, defaultdict
import gzip
import json
import re
from pathlib import Path
import sys
import tarfile

from jinja2 import Environment, StrictUndefined
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer
import yaml

from build import BACK, DATA, HERE, load, require, sha


def norm(s):
    return ' '.join(s.split())


def matches_shortened_documents(visible, documents):
    positions = {0}
    shortened = False
    for i,doc in enumerate(documents):
        separator = ' - ' if i+1<len(documents) else ''
        following = set()
        for start in positions:
            if visible.startswith(doc+separator,start):
                following.add(start+len(doc)+len(separator))
            end = visible.find('...'+separator,start+100)
            while end>=0 and end-start<len(doc):
                if doc.startswith(visible[start:end].rstrip()):
                    following.add(end+3+len(separator))
                    shortened = True
                end = visible.find('...'+separator,end+1)
        if not following:
            return False
        positions = following
    return shortened and len(visible) in positions


def main(cache,archive,residual=False,options=False,few=False):
    source = HERE/'wikihop-source.json'
    template_source = HERE/'flan-t0-templates.json'
    template_map = load(template_source)
    require(sha(archive)==template_map['promptsource_archive_sha256'],'template snapshot mismatch')
    configs = {r['config']:r['template_candidates'][0] for r in template_map['rows'] if r['config'].startswith('wiki_hop_original_')}
    with tarfile.open(archive) as package:
        member = next(m for m in package if m.name.endswith('/'+next(iter(configs.values()))['template_file']))
        raw = package.extractfile(member).read()
    import hashlib
    templates = yaml.load(raw,Loader=yaml.BaseLoader)['templates']
    env = Environment(undefined=StrictUndefined)
    tasks = {}
    for config,info in configs.items():
        require(hashlib.sha256(raw).hexdigest()==info['template_sha256'],'task template mismatch')
        text = templates[info['uuid']]['jinja'].split('{% endfor %}',1)[1]
        tasks[config] = env.from_string(text)
    records = defaultdict(list)
    for spec in load(source)['shards']:
        split = spec['path'].split('/')[1]
        path = cache/(split+'.parquet')
        require(sha(path)==spec['sha256'],'publisher split mismatch')
        for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
            for r in batch.to_pylist():
                passage=' - '.join(norm(v) for v in r['supports'])
                documents=[norm(v) for v in r['supports']] if residual or few else None
                records[passage[:48]].append((split,r['id'],passage,r['question'],r['answer'],r['candidates'],documents))
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__wiki_hop_original_' in line:
                r=orjson.loads(line)
                if r['locator'].startswith('flan__t0_fs' if few else 'flan__t0_zs'):
                    lo,hi=bases.get(r['locator'],(r['start'],r['start']))
                    require(hi==r['start'],'disjoint source')
                    bases[r['locator']]=(lo,r['end'])
    require(len(bases)==18,'missing WikiHop variants')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    results={}
    stem=('wikihop-options-residual' if options else 'wikihop-no-options-residual') if residual else 'wikihop-zero-shot'
    if few:
        stem='wikihop-few-shot'
    coverage=HERE/('wikihop-zero-shot-coverage.json' if options else 'wikihop-zsnoopt-coverage.json')
    target=HERE/(stem+'.jsonl.gz')
    review=defaultdict(list)
    if residual:
        for name,i,*_ in load(coverage)['unmatched']:
            if not options or name.startswith('flan__t0_zsopt_'):
                review[name].append(i)
    temp=target.with_suffix('.partial')
    with temp.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for name,(lo,hi) in sorted(bases.items()):
            folder=DATA/'tokenized_dfm11'/name
            task=tasks[name.split('__',2)[-1].removesuffix('.parquet')]
            a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
            require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
            selected=review[name] if residual else range(len(a))
            counts=Counter(scanned=len(selected))
            for pos in range(0,len(selected),256):
                rows=selected[pos:pos+256]
                prompts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i])].tolist() for i in rows],skip_special_tokens=False)
                answers=tok.decode_batch([backing[lo+int(c[i]):lo+int(c[i]+d[i])].tolist() for i in rows],skip_special_tokens=False)
                for i,text,answer in zip(rows,prompts,answers,strict=True):
                    if few:
                        segments=re.split(r'Information:\s+-\s+',text)[1:]
                        refs=[]
                        for j,segment in enumerate(segments):
                            body=norm(segment)
                            matched=[]
                            for split,identifier,passage,question,expected,choices,documents in records.get(body[:48],()):
                                rendered=task.render(question=question,answer=expected,answer_choices=choices)
                                q,y=map(norm,rendered.rsplit('|||',1))
                                if q not in body:
                                    continue
                                visible,tail=body.rsplit(q,1)
                                visible=visible.rstrip()
                                if visible==passage:
                                    mode='complete'
                                elif visible.endswith('...') and len(visible)>100 and passage.startswith(visible[:-3].rstrip()):
                                    mode='prefix'
                                elif matches_shortened_documents(visible,documents):
                                    mode='shortened_documents'
                                else:
                                    continue
                                # Match answers only within the response or the formatting after this question.
                                if j==len(segments)-1:
                                    field=answer.rstrip().removesuffix('<turn|>').strip()
                                    valid=answer.rstrip().endswith('<turn|>') and (norm(field)==y or any(
                                        norm(line).removeprefix('A: ').removeprefix('Answer: ')==y for line in field.splitlines()))
                                else:
                                    valid=any(norm(line).removeprefix('A: ').removeprefix('Answer: ').removeprefix('Ans: ')
                                              .removeprefix('output answer: ')==y for line in segment.splitlines()
                                              if norm(line) and norm(line) in tail)
                                matched.append([split,identifier,mode,valid])
                            refs.append(matched)
                            counts['questions']+=1
                            if matched:
                                counts['matched_support_and_question']+=1
                            if any(x[-1] for x in matched):
                                counts['corroborated_answer']+=1
                        if refs and all(refs):
                            counts['complete_prompt_assignments']+=1
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),refs])+b'\n')
                        continue
                    prompt=norm(text)
                    marker='Information: - '
                    if marker not in prompt or not answer.rstrip().endswith('<turn|>'):
                        continue
                    body=prompt.split(marker,1)[1];response=norm(answer.rstrip().removesuffix('<turn|>'))
                    hits=[]
                    for split,identifier,passage,question,expected,choices,documents in records.get(body[:48],()):
                        rendered=task.render(question=question,answer=expected,answer_choices=choices)
                        q,y=map(norm,rendered.rsplit('|||',1))
                        if y!=response or q not in body:
                            continue
                        visible=body.rsplit(q,1)[0].rstrip()
                        if visible==passage:
                            mode='complete'
                        elif visible.endswith('...') and len(visible)>100 and passage.startswith(visible[:-3].rstrip()):
                            mode='prefix'
                        elif residual and matches_shortened_documents(visible,documents):
                            mode='shortened_documents'
                        else:
                            continue
                        hits.append([split,identifier,mode])
                    if hits:
                        key='+'.join(sorted({x[0] for x in hits}))
                        counts[key+'_rows']+=1
                        counts[key+'_tokens']+=int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),hits])+b'\n')
            results[name]=counts
    temp.replace(target)
    receipt=dict(source_sha256=sha(source),template_register_sha256=sha(template_source),records_sha256=sha(target),backing=load(HERE/'backing.json')['digest'],variants=results)
    if residual:
        receipt['coverage_sha256']=sha(coverage)
    (HERE/(stem+'.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    print(results)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:3]),residual='--residual' in sys.argv[3:],options='--options' in sys.argv[3:],few='--few-shot' in sys.argv[3:])
