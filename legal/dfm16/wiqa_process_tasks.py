"""Reconcile each retained WIQA first/last-step prompt and answer with the publisher."""
from collections import Counter, defaultdict
import argparse
import re
import gzip
import json
from pathlib import Path
import tarfile
import zipfile

import ahocorasick
from jinja2 import Environment
import numpy as np
from tokenizers import Tokenizer
import yaml
from build import BACK, DATA, HERE, load, require, sha


def norm(text):
    return ' '.join(text.split())


def main(archive,templates,annotated=False):
    source = load(HERE/'wiqa-source.json')
    require(sha(archive)==source['archive_sha256'],'WIQA changed')
    processes = set()
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            for row in map(json.loads,z.open(name)):
                q = row['question']
                annotations = (q['stem'],q['answer_label'],q['answer_label_as_choice'],row['metadata']['question_type']) if annotated else ()
                processes.add((tuple(q['para_steps']),name.split('.')[0],row['metadata']['para_id'],annotations))
    reg = load(HERE/'flan-t0-templates.json')
    require(sha(templates)==reg['promptsource_archive_sha256'],'templates changed')
    selected = {r['config'] for r in load(HERE/'wiqa-template-fields.json')['configs'] if r['paragraph_only'] != annotated}
    configs = {r['config']:r for r in reg['rows'] if r['config'] in selected}
    specs = [r['template_candidates'][0] for r in configs.values()]
    with tarfile.open(templates) as package:
        member = next(m for m in package if m.name.endswith('/'+specs[0]['template_file']))
        tasks = yaml.load(package.extractfile(member),Loader=yaml.BaseLoader)['templates']
    matchers = {}
    markers = {}
    for config,row in configs.items():
        template = tasks[row['template_candidates'][0]['uuid']]['jinja']
        render = Environment().from_string(template)
        candidates = defaultdict(set)
        for steps,split,pid,annotation in processes:
            fields = dict(question_para_step=steps)
            if annotated:
                fields.update(zip(('question_stem','answer_label','answer_label_as_choice','metadata_question_type'),annotation,strict=True))
            prompt,answer = map(norm,render.render(fields).split('|||'))
            require(bool(prompt and answer),'empty publisher task')
            candidates[prompt].add((answer,split,pid))
        auto = ahocorasick.Automaton()
        for text,values in candidates.items():
            auto.add_word(text,(len(text),values))
        auto.make_automaton()
        matchers[config] = auto
        markers[config] = 'Process: -' if annotated else next(s.strip().strip('- ') for s in template.splitlines() if 'What ' in s)
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__wiqa_' in line:
                r=json.loads(line)
                if r['locator'].split('__')[-1].removesuffix('.parquet') not in selected:
                    continue
                lo,end=bases.get(r['locator'],(r['start'],r['start']))
                require(end==r['start'],'disjoint locator')
                bases[r['locator']]=lo,r['end']
    require({k:hi-lo for k,(lo,hi) in bases.items()}=={f'flan__{v}__{c}.parquet':n for c,r in configs.items() for v,n in r['tokens_by_variant'].items()},'coverage changed')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    counts=Counter()
    exceptions=[]
    for name,(lo,hi) in sorted(bases.items()):
        config=name.split('__')[-1].removesuffix('.parquet')
        folder=DATA/'tokenized_dfm11'/name
        a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        for pos in range(0,len(a),128):
            rows=range(pos,min(pos+128,len(a)))
            texts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i]+d[i])].tolist() for i in rows],skip_special_tokens=False)
            for i,text in zip(rows,texts,strict=True):
                text=norm(text)
                hits=[(end-length+1,end+1,values) for end,(length,values) in matchers[config].iter(text)]
                slots=text.count(markers[config])
                labels=[]
                for j,(_,end,values) in enumerate(hits):
                    tail=text[end:hits[j+1][0] if j+1<len(hits) else len(text)]
                    labels.append({(s,p) for answer,s,p in values if (re.search(r'(?<!\w)'+re.escape(answer)+r'(?!\w)',tail) if annotated else answer in tail)})
                counts['examples']+=1
                counts['tokens']+=int(b[i]+d[i])
                if slots==len(hits) and slots and all(len(v)==1 and next(iter(v))[0]=='train' for v in labels):
                    counts['matched_examples']+=1
                    counts['matched_tasks']+=slots
                else:
                    exceptions.append([name,i,lo+int(a[i]),lo+int(c[i]+d[i]),slots,len(hits),[sorted(v) for v in labels]])
    (HERE/('wiqa-annotation-coverage.json' if annotated else 'wiqa-process-coverage.json')).write_text(json.dumps(dict(archive_sha256=source['archive_sha256'],backing=reg['backing'],counts=counts,exceptions=exceptions))+'\n')
    print(counts,len(exceptions))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    parser.add_argument('templates',type=Path)
    parser.add_argument('--annotated',action='store_true')
    main(**vars(parser.parse_args()))
