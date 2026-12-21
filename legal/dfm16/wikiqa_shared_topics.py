"""Locate WikiQA answer-to-topic tasks shared with held-out splits."""
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
from tokenizers import Tokenizer
from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    name = 'wiki_qa_Topic_Prediction_Answer_Only'
    path = HERE/'wikiqa-template-overlap.json'
    comparisons = load(path)
    require(sha(archive)==comparisons['archive_sha256'],'archive changed')
    candidates = defaultdict(set)
    with zipfile.ZipFile(archive) as z:
        with z.open('WikiQACorpus/WikiQA-train.tsv') as raw:
            rows = {(r['QuestionID'],r['SentenceID']):r for r in csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8-sig'),delimiter='\t',quoting=csv.QUOTE_NONE)}
        for comparison in ('train_dev','train_test'):
            for train,_ in comparisons['configs'][name][comparison]['matching_rows']:
                for key in train:
                    r=rows[tuple(key)]
                    sentence=' '.join(r['Sentence'].split())
                    candidates[f'Determine the topic of the passage. "{sentence}" Topic:'].add((comparison,r['DocumentTitle']))
    matcher=ahocorasick.Automaton()
    for prompt,refs in candidates.items():
        matcher.add_word(prompt,sorted(refs))
    matcher.make_automaton()
    totals=Counter()
    out=[]
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    suffix='__'+name+'.parquet'
    bases={}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if suffix.encode() in line:
                r=json.loads(line)
                lo,end=bases.get(r['locator'],(r['start'],r['start']))
                require(end==r['start'],'disjoint locator')
                bases[r['locator']]=lo,r['end']
    require(len(bases)==4 and sum(hi-lo for lo,hi in bases.values())==load(HERE/'wikiqa-source.json')['configs'][name]['tokens'],'locator total changed')
    for locator,(lo,hi) in sorted(bases.items()):
        root=DATA/'tokenized_dfm11'/locator
        a,b,c,d=[np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'index mismatch')
        for pos in range(0,len(a),128):
            indices=range(pos,min(pos+128,len(a)))
            texts=tok.decode_batch([backing[lo+int(a[i]):lo+int(c[i]+d[i])].tolist() for i in indices],skip_special_tokens=False)
            for i,text in zip(indices,texts,strict=True):
                totals['examples']+=1
                hits=[]
                for j,chunk in enumerate(' '.join(text.split()).split('Determine the topic of the passage.')[1:]):
                    task='Determine the topic of the passage.'+chunk
                    for end,refs in matcher.iter(task):
                        hits.append([j,[(split,title,title in task[end+1:]) for split,title in refs]])
                if hits:
                    out.append([locator,i,lo+int(a[i]),lo+int(c[i]+d[i]),hits])
                    totals['flagged_examples']+=1
                    totals['whole_example_tokens']+=int(b[i]+d[i])
    (HERE/'wikiqa-shared-topic-ranges.json').write_text(json.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],comparison_sha256=sha(path),counts=totals,rows=out))+'\n')
    print(totals)


if __name__=='__main__':
    main(Path(sys.argv[1]))
