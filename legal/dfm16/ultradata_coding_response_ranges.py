"""Verify held-out problem statements in the decoded physical assistant target."""
from pathlib import Path
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from cascade_source_ranges import locate_inputs
from miromind_query_origins import read
from ultradata_code_origins import original_questions
from ultradata_target_counts import read_indices


def main():
    source = 'ultradata-coding-response-overlap.json.gz'
    native = read(source)
    editions = load(HERE/'code-original-editions.json')
    require(sha(HERE/'code-original-editions.json')==native['editions_sha256'],'edition mismatch')
    rows = [(s['directory'],[(i,h) for i,label,h in s['matches']]) for s in native['shards'] if s['matches']]
    ranges,_,_ = locate_inputs([(loc,[(i,str(i)) for i,h in rows]) for loc,rows in rows])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    refs = {}
    evidence = []
    pos = 0
    registry = {s['directory']:s for s in load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']}
    counts = {s['directory']:s for s in read('ultradata-target-counts.json.gz')['shards']}
    for loc,hits in rows:
        rec = registry[loc]
        sizes = np.ones(counts[loc]['inputs'],dtype=np.int64)
        for i,k in counts[loc]['target_count_exceptions']:
            sizes[i] = k
        offsets = np.r_[0,sizes.cumsum()]
        _,prompt,_,_ = read_indices(Path(rec['original']))
        for i,matches in hits:
            lo,hi,group = ranges[pos]
            pos += 1
            require(group==str(i),'range mismatch')
            text = tok.decode(backing[lo+int(prompt[offsets[i]]):hi].tolist(),skip_special_tokens=False)
            for _,field,start,end,orig in matches:
                for f,j in orig:
                    if f not in refs:
                        refs[f] = original_questions(Path('/var/tmp/dfm16-code-origins'),editions[f])
                    require(refs[f][j] in text,'benchmark statement absent from physical target')
            evidence.append(dict(locator=loc,input=i,start=lo,end=hi,hits=matches))
    dst = HERE/'ultradata-coding-response-ranges.json'
    dst.write_bytes(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/source),ranges=evidence),option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(len(evidence),sum(r['end']-r['start'] for r in evidence))


if __name__=='__main__':
    main()
