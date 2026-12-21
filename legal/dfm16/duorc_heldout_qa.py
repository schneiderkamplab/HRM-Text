"""Compare the active story-building prompt's QA field with held-out QA for that movie."""
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(source, output=None):
    index = load(HERE/'duorc-targets.json')
    path = HERE/'duorc-targets.npy'
    require(sha(path)==index['ranges_sha256'],'response index changed')
    ranges = np.load(path,mmap_mode='r')
    records = index['publisher_rows']
    known = defaultdict(lambda: defaultdict(list))
    for filename,digest in index['files'].items():
        if filename.endswith('_train.json'):
            continue
        p = source/filename
        require(sha(p)==digest,'publisher file changed')
        for movie in load(p):
            for qa in movie['qa']:
                for answer in qa['answers']:
                    field = ' '.join((qa['question']+' '+answer).split())
                    known[movie['id']][field].append([p.stem,qa['id']])
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'__duorc_' in line and b'_build_story_around_qa.parquet' in line:
                r = orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    require(len(bases)==8,'expected eight native variants')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    marker = 'Build a movie plot around this:'
    counts = Counter()
    matches = []
    overlap = {r[0] for r in load(HERE/'duorc-split-check.json')['matching_ranges']}
    for name,base in bases.items():
        folder = DATA/'tokenized_dfm11'/name
        inst,resp = [np.load(folder/(k+'.npy')) for k in ('inst_start','resp_start')]
        lo,hi = ranges[:,0].searchsorted([base,base+int(resp[-1])+1])
        for start,end,idx in ranges[lo:hi]:
            counts['identified_responses']+=1
            movie = records[idx][1]
            if movie not in known:
                continue
            j = resp.searchsorted(int(start)-base)
            require(int(resp[j])+base==start,'prompt offset mismatch')
            first = base+int(inst[j])
            tail = backing[max(first,int(start)-256):start]
            text = tok.decode(tail.tolist(),skip_special_tokens=False)
            if marker not in text:
                text = tok.decode(backing[first:start].tolist(),skip_special_tokens=False)
            counts['same_movie_searched']+=1
            if int(start) in overlap:
                counts['plot_overlap_searched']+=1
            if marker not in text:
                counts['missing_marker']+=1
                continue
            field = ' '.join(text.rsplit(marker,1)[1].strip().splitlines()[0].split())
            hits = known[movie].get(field)
            if not hits:
                tail = text.rsplit(marker,1)[1].strip()
                for suffix in ('???\noutput answer:<turn|>\n<|turn>model','<turn|>\n<|turn>model'):
                    if tail.endswith(suffix):
                        hits = known[movie].get(' '.join(tail.removesuffix(suffix).split()))
                        break
            if hits:
                matches.append([first,int(start),int(end),int(idx),hits])
                counts['matched']+=1
                counts['matched_with_plot_overlap']+=int(int(start) in overlap)
    require(counts['identified_responses']==len(ranges),'missing identifiable responses')
    receipt = dict(backing=index['backing'],ranges_sha256=sha(path),source_index_sha256=sha(HERE/'duorc-targets.json'),
                   counts=counts,match_columns=['prompt_start','response_start','response_end','publisher_row','held_out_file_and_qa_ids'],
                   matches=matches)
    (output or HERE/'duorc-heldout-qa.json').write_text(json.dumps(receipt)+'\n')
    print(counts)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
