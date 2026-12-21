"""Join residual retained examples on a complete question and 64 passage words."""
from collections import defaultdict, Counter
import json
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
from tokenizers import Tokenizer
from build import BACK, HERE, load, require, sha


def main(archive):
    scan = HERE/'adversarial-qa-native-passages.json'
    receipt = load(scan)
    require(sha(archive)==receipt['archive_sha256'],'archive changed')
    candidates = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            for article in json.loads(z.read('combined/'+split+'.json'))['data']:
                for p in article['paragraphs']:
                    words = p['context'].split()
                    for fragment in {' '.join(words[:64]),' '.join(words[-64:])}:
                        candidates[fragment].extend((split,q['id'],' '.join(q['question'].split())) for q in p['qas'])
    matcher = ahocorasick.Automaton()
    for fragment,rows in candidates.items():
        matcher.add_word(fragment,rows)
    matcher.make_automaton()
    tokens = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = []
    counts = Counter()
    for locator,index,start,end,status in receipt['exceptions']:
        require(status=='no_complete_passage','review new full-passage exception first')
        text = ' '.join(tok.decode(tokens[start:end].tolist(),skip_special_tokens=False).split())
        hits = sorted({(s,qid) for _,entries in matcher.iter(text) for s,qid,q in entries if q and q in text})
        counts['+'.join(sorted({s for s,_ in hits})) or 'unresolved'] += 1
        out.append([locator,index,start,end,hits])
    (HERE/'adversarial-qa-partial-joins.json').write_text(json.dumps(dict(scan_sha256=sha(scan),counts=counts,rows=out))+'\n')
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
