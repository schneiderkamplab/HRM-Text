"""Preserve the localized differences in nonidentical EMEA release pairs."""
from collections import Counter
import difflib
from hashlib import sha256
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha
from opus_emea_identity import read_pairs


def main(aggregate,numbered):
    evidence = HERE/'opus-emea-numbered-release.json'
    receipt = load(evidence)
    base = load(HERE/'opus-elrc-emea-release.json')
    require(sha(aggregate)==base['release_sha256'] and sha(numbered)==receipt['numbered_archive_sha256'],'archive changed')
    wanted = set(receipt['unmatched_aggregate_rows'])
    require(not receipt['ambiguous_duplicate_rows'],'duplicate ambiguity')
    counts = Counter()
    original = {}
    for i,pair in enumerate(read_pairs(aggregate)):
        if i in wanted:
            original[i]=pair
        else:
            counts[sha256(orjson.dumps(pair)).digest()]+=1
    alternatives = {}
    for j,pair in enumerate(read_pairs(numbered)):
        key=sha256(orjson.dumps(pair)).digest()
        if counts[key]:
            counts[key]-=1
        else:
            alternatives[j]=pair
    require(not any(counts.values()) and len(alternatives)==len(original)==30,'incomplete release difference')
    matches = {}
    for i,pair in original.items():
        scores = []
        for j,candidate in alternatives.items():
            ratios = [difflib.SequenceMatcher(None,a,b,autojunk=False).ratio() for a,b in zip(pair,candidate)]
            scores.append((min(ratios),j))
        scores.sort(reverse=True)
        best,j = scores[0]
        require(best>scores[1][0],'ambiguous source candidate')
        edits = {}
        for lang,a,b in zip(('da','en'),pair,alternatives[j],strict=True):
            edits[lang] = [dict(aggregate_offset=x,numbered_offset=u,aggregate=a[x:y],numbered=b[u:v])
                           for op,x,y,u,v in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
        matches[i]=dict(numbered_row=j,min_language_similarity=best,runner_up_similarity=scores[1][0],edits=edits)
    require(len({m['numbered_row'] for m in matches.values()})==30,'candidates collide')
    result=dict(source_sha256=sha(evidence),method='best minimum character similarity across both languages among unmatched rows',
                candidates={str(i):m for i,m in matches.items()})
    (HERE/'opus-emea-release-variants.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(min(m['min_language_similarity'] for m in matches.values()),max(m['runner_up_similarity'] for m in matches.values()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
