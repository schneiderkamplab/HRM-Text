"""Decode flagged zero-shot answer ordinals against visible choices and publisher order."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tarfile

import numpy as np
from tokenizers import Tokenizer
from build import BACK, HERE, load, require, sha


def main(plain):
    source = load(HERE/'socialiqa-source.json')
    require(sha(plain)==source['author_archives']['socialIQa_v1.4']['sha256'],'archive changed')
    with tarfile.open(plain) as z:
        records = {split:list(map(json.loads,z.extractfile(f'socialIQa_v1.4_{split}.jsonl'))) for split in ('trn','dev','tst')}
    refs = HERE/'socialiqa-flagged-replay.json'
    boundaries = {r[2]:r[3] for r in load(HERE/'socialiqa-flagged-contexts.json')['rows']}
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = []
    counts = Counter()
    for name,i,lo,hi,key,matches,literal in load(refs)['rows']:
        if '__t0_zs' not in name or literal:
            continue
        mid = boundaries[lo]
        prompt = tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False)
        target = tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False).strip().removesuffix('<turn|>').strip()
        label = target.lower().strip('[](). ')
        ordinal = next((seq.index(label) for seq in [('a','b','c'),('1','2','3'),('i','ii','iii')] if label in seq),None)
        require(ordinal is not None,'unknown answer symbol')
        visible = []
        inferred = []
        for split,index,version,answer in matches:
            row = records[split][index]
            choices = ['Yes','No'] if 'Check_if_a_random' in name else [row['answer'+k] for k in 'ABC']
            if ordinal>=len(choices):
                continue
            if choices[ordinal]!=answer:
                continue
            item=[split,index,version,answer]
            inferred.append(item)
            pattern = r'(?<!\w)'+re.escape(target)+r'\s+'+re.escape(answer)+r'(?!\w)'
            if re.search(pattern,prompt,re.IGNORECASE):
                visible.append(item)
        out.append(dict(locator=name,index=i,start=lo,end=hi,context_row=key,target=target,ordinal=ordinal,
                        visible_matches=visible,publisher_order_matches=inferred))
        counts['visible' if visible else 'publisher_order_only' if inferred else 'unresolved'] += 1
    (HERE/'socialiqa-option-replay.json').write_text(json.dumps(dict(source_sha256=sha(refs),counts=counts,rows=out),indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
