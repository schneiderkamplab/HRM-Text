"""Reconcile single-question DBpedia title prompts and labels against pinned splits."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys

import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(cache, few_shot=False):
    source = HERE/'dbpedia14-source.json'
    lookup = {}
    labels = ['company','educational institution','artist','athlete','office holder','mean of transportation',
              'building','natural place','village','animal','plant','album','film','written work']
    for spec in load(source)['shards']:
        path = cache/spec['url'].split('/')[-1]
        require(sha(path)==spec['sha256'],'publisher split changed')
        split = path.name.split('-')[0]
        offset = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['title','label']):
            for r in batch.to_pylist():
                key = (r['title'],labels[r['label']])
                lookup[key] = (split,offset) if key not in lookup else None
                offset += 1
        require(offset==spec['rows'],'publisher count mismatch')
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__dbpedia_14_given_a_list_of_category_what_does_the_title_belong_to.parquet' in line:
                r = orjson.loads(line)
                name = r['locator']
                if name.startswith('flan__t0_fs' if few_shot else 'flan__t0_zs'):
                    lo,hi = bases.get(name,(r['start'],r['start']))
                    require(hi==r['start'],'disjoint native source')
                    bases[name] = (lo,r['end'])
    require(len(bases)==2,'title variants missing')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    results = {}
    kind = 'few-shot' if few_shot else 'zero-shot'
    target = HERE/f'dbpedia14-{kind}-titles.jsonl.gz'
    temp = target.with_suffix('.partial')
    marker = '", given a list of categories:'
    question = marker+' company, educational institution, artist, athlete, office holder, mean of transportation, building, natural place, village, animal, plant, album, film or written work, what category does the title belong to?'
    label_pattern = re.compile(r'(?<!\w)('+'|'.join(labels)+r')(?!\w)',re.I)
    title_lookup = {title:(label,hit) for (title,label),hit in lookup.items()}
    require(len(title_lookup)==len(lookup),'nonunique publisher title')
    with temp.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for name,(lo,hi) in sorted(bases.items()):
            folder = DATA/'tokenized_dfm11'/name
            a,b,c,d = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
            require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
            counts = Counter(scanned=len(a))
            for pos in range(0,len(a),512):
                rows = range(pos,min(pos+512,len(a)))
                prompts = tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i])].tolist() for i in rows],skip_special_tokens=False)
                answers = tok.decode_batch([backing[lo+int(c[i]):lo+int(c[i]+d[i])].tolist() for i in rows],skip_special_tokens=False)
                for i,prompt,answer in zip(rows,prompts,answers,strict=True):
                    if few_shot:
                        parts = prompt.split(question)
                        counts['recognized_questions'] += len(parts)-1
                        if len(parts)<2 or prompt.count(marker)!=len(parts)-1:
                            counts['unparsed_prompt'] += 1
                            continue
                        titles = []
                        for part in parts[:-1]:
                            hits = [(m.start(),title_lookup[part[m.end():]]) for m in re.finditer('"',part)
                                    if part[m.end():] in title_lookup]
                            titles.append(hits[0] if len(hits)==1 else None)
                        references = []
                        for j,hit in enumerate(titles):
                            if hit is None or hit[1][1] is None:
                                references.append(None)
                                continue
                            label,identity = hit[1]
                            if j==len(titles)-1:
                                body = answer.rstrip().removesuffix('<turn|>').strip().lower()
                                valid = answer.rstrip().endswith('<turn|>') and body in (
                                    label, 'a: '+label, label+'\n-----', label+'\n------')
                            elif titles[j+1] is not None:
                                tail = parts[j+1][:titles[j+1][0]]
                                valid = [v.lower() for v in label_pattern.findall(tail)]==[label]
                            else:
                                valid = False
                            references.append(identity if valid else None)
                            if valid:
                                role = 'active' if j==len(titles)-1 else 'demo'
                                counts[role+'_'+identity[0]] += 1
                        if all(references):
                            counts['fully_matched_examples'] += 1
                            counts['fully_matched_tokens'] += int(b[i]+d[i])
                        writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),references])+b'\n')
                        continue
                    if prompt.count(marker)!=1 or not answer.rstrip().endswith('<turn|>'):
                        continue
                    label = answer.rstrip().removesuffix('<turn|>').strip().lower()
                    prefix = prompt.split(marker)[0]
                    matches = [lookup[(prefix[j+1:],label)] for j in range(len(prefix)) if prefix[j]=='"' and (prefix[j+1:],label) in lookup]
                    if len(matches)!=1 or matches[0] is None:
                        continue
                    split,row = matches[0]
                    counts[split+'_examples'] += 1
                    counts[split+'_tokens'] += int(b[i]+d[i])
                    writer.write(orjson.dumps([lo+int(a[i]),lo+int(c[i]),lo+int(c[i]+d[i]),split,row])+b'\n')
            results[name] = counts
    temp.replace(target)
    receipt = dict(backing=load(HERE/'backing.json')['digest'],source_sha256=sha(source),records_sha256=sha(target),variants=results)
    (HERE/f'dbpedia14-{kind}-titles.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(results)


if __name__ == '__main__':
    main(Path(sys.argv[1]),few_shot=sys.argv[2:]==['--few-shot'])
