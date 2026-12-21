"""Find archived abstracts matching the complete visible passage before a FLAN ellipsis."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha


def main(cache):
    coverage = HERE/'dbpedia14-zero-shot-abstract-coverage.json'
    unresolved = load(coverage)['unmatched']
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    prompts = {}
    prefixes = set()
    for name,i,a,b,c in unresolved:
        question = ' '.join(tok.decode(backing[a:b].tolist(),skip_special_tokens=False).split())
        answer = tok.decode(backing[b:c].tolist(),skip_special_tokens=False).rstrip()
        require(answer.endswith('<turn|>'),'invalid label framing')
        prompts[a] = question,answer.removesuffix('<turn|>').strip().lower()
        prefixes.update(question[j:j+48] for j in range(len(question)-47))
    candidates = defaultdict(list)
    for spec in load(HERE/'dbpedia14-source.json')['shards']:
        path = cache/spec['url'].split('/')[-1]
        require(sha(path)==spec['sha256'],'publisher split changed')
        split = path.name.split('-')[0]
        offset = 0
        for batch in pq.ParquetFile(path).iter_batches():
            for row in batch.to_pylist():
                content = ' '.join(row['content'].split())
                if content[:48] in prefixes:
                    candidates[content[:48]].append((content,' '.join(row['title'].split()),row['label'],split,offset))
                offset += 1
    labels = ['company','educational institution','artist','athlete','office holder','mean of transportation',
              'building','natural place','village','animal','plant','album','film','written work']
    cats = ', '.join(labels[:-1])+' or '+labels[-1]
    result = []
    counts = Counter()
    for name,i,a,b,c in unresolved:
        prompt,label = prompts[a]
        hits = []
        for j in range(len(prompt)-47):
            for content,title,idx,split,row in candidates.get(prompt[j:j+48],()):
                if labels[idx]!=label:
                    continue
                k=48
                while k<len(content) and j+k<len(prompt) and content[k]==prompt[j+k]:
                    k+=1
                # A period at the truncation boundary can be either punctuation or framing.
                for length in range(k,max(99,k-4),-1):
                    end=j+length
                    if not prompt.startswith('...',end) or length>=len(content):
                        continue
                    before,after=prompt[:j],prompt[end+3:]
                    if '_pick_one_category_' in name:
                        valid=before.endswith('Pick one category for the following text. The options are - '+cats+'. '+title+' - ') and after.startswith(('<turn|>',' '))
                    elif '_given_a_choice_' in name:
                        valid=before.endswith(title+' - ') and after.startswith(' Given a choice of categories '+cats+', the text refers to which one?')
                    else:
                        valid=after.startswith(' Given a list of categories: '+cats+', what category does the paragraph belong to?')
                    if valid:
                        hits.append([split,row,length,len(content)])
                        break
        result.append(dict(bounds=[a,b,c],candidates=hits))
        counts['matched' if hits else 'unmatched']+=1
    (HERE/'dbpedia14-truncated-abstracts.json').write_text(json.dumps(dict(coverage_sha256=sha(coverage),counts=counts,rows=result))+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
