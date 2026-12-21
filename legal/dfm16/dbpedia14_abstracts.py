"""Verify retained abstracts with the complete publisher text and rendered T0 task."""
from collections import Counter, defaultdict
import gzip
import json
import re
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(cache, few_shot=False, residual=False):
    source = HERE/'dbpedia14-source.json'
    review_file = HERE/'dbpedia14-few-shot-review.json'
    review_rows = defaultdict(list)
    if residual:
        for row in load(review_file)['examples']:
            review_rows[row['locator']].append(row['native_row'])
    labels = ['company','educational institution','artist','athlete','office holder','mean of transportation',
              'building','natural place','village','animal','plant','album','film','written work']
    categories = ', '.join(labels[:-1])+' or '+labels[-1]
    pick = 'Pick one category for the following text. The options are - '+categories+'. '
    choice = ' Given a choice of categories '+categories+', the text refers to which one?'
    paragraph = ' Given a list of categories: '+categories+', what category does the paragraph belong to?'
    anchors = defaultdict(list)
    for spec in load(source)['shards']:
        path = cache/spec['url'].split('/')[-1]
        require(sha(path)==spec['sha256'],'publisher split changed')
        split = path.name.split('-')[0]
        offset = 0
        for batch in pq.ParquetFile(path).iter_batches():
            for row in batch.to_pylist():
                content = ' '.join(row['content'].split())
                if content:
                    anchors[content[:24]].append((content,' '.join(row['title'].split()),labels[row['label']],split,offset))
                offset += 1
        require(offset==spec['rows'],'publisher count mismatch')
    matcher = ahocorasick.Automaton()
    for prefix, rows in anchors.items():
        matcher.add_word(prefix,(len(prefix),rows))
    matcher.make_automaton()
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__dbpedia_14_' in line:
                r=orjson.loads(line)
                name=r['locator']
                if name.startswith('flan__t0_fs' if few_shot else 'flan__t0_zs') and '_does_the_title_belong_to' not in name:
                    lo,hi=bases.get(name,(r['start'],r['start']))
                    require(hi==r['start'],'disjoint source')
                    bases[name]=(lo,r['end'])
    require(len(bases)==6,'missing abstract variants')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    results={}
    kind='few-shot-residual' if residual else 'few-shot' if few_shot else 'zero-shot'
    target=HERE/f'dbpedia14-{kind}-abstracts.jsonl.gz'
    label_pattern=re.compile(r'(?<!\w)('+'|'.join(labels)+r')(?!\w)',re.I)
    temp=target.with_suffix('.partial')
    with temp.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for name,(lo,hi) in sorted(bases.items()):
            folder=DATA/'tokenized_dfm11'/name
            a,b,c,d=[np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
            require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
            selected=review_rows[name] if residual else range(len(a))
            counts=Counter(scanned=len(selected))
            for pos in range(0,len(selected),512):
                rows=selected[pos:pos+512]
                prompts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i])].tolist() for i in rows],skip_special_tokens=False)
                answers=tok.decode_batch([backing[lo+int(c[i]):lo+int(c[i]+d[i])].tolist() for i in rows],skip_special_tokens=False)
                for i,text,answer in zip(rows,prompts,answers,strict=True):
                    prompt=' '.join(text.split())
                    label=answer.rstrip().removesuffix('<turn|>').strip().lower()
                    if few_shot:
                        marker = pick if '_pick_one_category_' in name else choice if '_given_a_choice_' in name else paragraph
                        positions = [m.start() for m in re.finditer(re.escape(marker),prompt)]
                        groups = {v:[] for v in positions}
                        for end,(length,entries) in matcher.iter(prompt):
                            start=end-length+1
                            for content,title,expected,split,idx in entries:
                                stop=start+len(content)
                                if not prompt.startswith(content,start):
                                    if not residual:
                                        continue
                                    # FLAN shortened long abstracts with a literal ellipsis.
                                    ellipsis=prompt.find('...',start+1900)
                                    while ellipsis>=0 and ellipsis-start<len(content):
                                        retained=prompt[start:ellipsis]
                                        tail = prompt[ellipsis+3:]
                                        framed = tail.startswith((' ','<turn|>')) if marker==pick else tail.startswith(marker)
                                        if content.startswith(retained) and framed and not content.startswith(retained+'...'):
                                            break
                                        ellipsis=prompt.find('...',ellipsis+1)
                                    else:
                                        continue
                                    stop=ellipsis+3
                                heading=title+' - '
                                if marker==pick:
                                    qstart=start-len(heading)-len(pick)
                                    if qstart in groups and prompt.startswith(pick+heading,qstart):
                                        groups[qstart].append((qstart,stop,expected,split,idx))
                                elif stop in groups:
                                    qstart=start
                                    if marker==choice:
                                        qstart=start-len(heading)
                                        if qstart<0 or not prompt.startswith(heading,qstart):
                                            continue
                                    groups[stop].append((qstart,stop+len(marker),expected,split,idx))
                        refs=[]
                        for j,pos_marker in enumerate(positions):
                            hits=set()
                            for left,right,expected,split,idx in groups[pos_marker]:
                                if j==len(positions)-1:
                                    valid = answer.rstrip().endswith('<turn|>') and label in (
                                        expected,'a: '+expected,expected+'\n-----',expected+'\n------')
                                else:
                                    if residual and marker==paragraph:
                                        # Read the answer immediately after this question, before the next abstract.
                                        tail=prompt[right:]
                                        pattern=(r'^\s*(?:(?:\(?(?:answer|ans|a)\)?[.:]?|'
                                                 r'\*+(?:answer|ans|a)\*+)\s*)?'
                                                 +re.escape(expected)+r'(?=\s|$)')
                                        if re.match(pattern,tail,re.I):
                                            hits.add((split,idx))
                                            continue
                                    following=groups[positions[j+1]]
                                    valid=bool(following) and all(
                                        [v.lower() for v in label_pattern.findall(prompt[right:nxt[0]])]==[expected]
                                        for nxt in following)
                                if valid:
                                    hits.add((split,idx))
                            refs.append(sorted(hits))
                            role='active' if j==len(positions)-1 else 'demo'
                            category='+'.join(sorted({sp for sp,idx in hits})) or 'unresolved'
                            counts[role+'_'+category]+=1
                        if refs and all(refs):
                            counts['fully_matched_examples']+=1
                            counts['fully_matched_tokens']+=int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),refs])+b'\n')
                        continue
                    candidates=set()
                    if answer.rstrip().endswith('<turn|>'):
                        for end,(length,entries) in matcher.iter(prompt):
                            start=end-length+1
                            for content,title,expected,split,idx in entries:
                                if expected!=label or not prompt.startswith(content,start):
                                    continue
                                before=prompt[:start]
                                after=prompt[start+len(content):]
                                if '_pick_one_category_' in name:
                                    valid=before.endswith(pick+title+' - ')
                                elif '_given_a_choice_' in name:
                                    valid=before.endswith(title+' - ') and after.startswith(choice)
                                else:
                                    valid=after.startswith(paragraph)
                                if valid:
                                    candidates.add((split,idx))
                    if candidates:
                        status=next(iter(candidates))[0] if len(candidates)==1 else 'ambiguous'
                        counts[status+'_examples']+=1
                        counts[status+'_tokens']+=int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),sorted(candidates)])+b'\n')
            results[name]=counts
    temp.replace(target)
    receipt=dict(source_sha256=sha(source),backing=load(HERE/'backing.json')['digest'],records_sha256=sha(target),variants=results)
    if residual:
        receipt['review_sha256']=sha(review_file)
    (HERE/f'dbpedia14-{kind}-abstracts.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(results)


if __name__=='__main__':
    main(Path(sys.argv[1]),few_shot='--few-shot' in sys.argv[2:],residual='--residual' in sys.argv[2:])
