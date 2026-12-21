"""Measure non-overlapping physical support tokens by strongest historical text match."""
from collections import Counter, defaultdict
import gzip
from pathlib import Path
import sys

import ijson
import orjson

from build import HERE, load, require, sha


def main(names):
    order = ('exact_paragraph','exact_across_paragraphs','complete_after_typographic_normalization',
             'complete_casefolded_word_sequence','unresolved')
    by_hash = defaultdict(list)
    inputs = {}
    groups = set()
    for name in names:
        source = HERE/name
        variants = source.with_name(source.stem+'-variant-check.json')
        result = load(variants)
        data = load(source)
        require(sha(source)==result['source_sha256'],'revision evidence changed')
        groups.add(data['group'])
        inputs.update({p.name:sha(p) for p in (source,variants)})
        for r in result['rows']:
            by_hash[r['h']].append(r)
    group, = groups
    credits_file = HERE/'wikihop-physical-credit-candidates.json.gz'
    credits = orjson.loads(gzip.open(credits_file).read())['credits']
    require(set(by_hash)=={h for h,r in credits.items() if r['kind']==group},'incomplete passage set')
    ranks = {h:min(order.index(r['kind']) if r['kind']!='no_revision' else len(order)-1 for r in rows)
             for h,rows in by_hash.items()}
    slices = HERE/'wikihop-drqa-passage-tokens.json.gz'
    require(sha(slices)==load(HERE/'wikihop-drqa-passage-verification.json')['slices_sha256'],'slice evidence changed')
    totals = Counter()
    occurrences = Counter()
    seen = set()
    with gzip.open(slices) as f:
        for start,end,_,matches in ijson.items(f,'ranges.item'):
            marks = []
            for lo,hi,h in matches:
                if h in ranks:
                    marks.extend([(lo,1,ranks[h]),(hi,-1,ranks[h])])
                    occurrences[order[ranks[h]]] += 1
                    seen.add(h)
            if marks:
                active = Counter()
                last = start
                for pos,delta,rank in sorted(marks):
                    if pos>last and active:
                        totals[order[min(active)]] += pos-last
                    active[rank] += delta
                    if not active[rank]:
                        del active[rank]
                    last = pos
                require(not active,'unbalanced passage offsets')
    require(seen==set(ranks) and sum(totals.values())==load(HERE/'wikihop-title-token-scope.json')['disjoint_token_totals'][group],
            'token attribution incomplete')
    result = dict(inputs=inputs,group=group,credits_sha256=sha(credits_file),slices_sha256=sha(slices),
                  passages=Counter(order[v] for v in ranks.values()),occurrences=occurrences,disjoint_tokens=totals,
                  revisions=by_hash)
    path = HERE/('wikihop-revision-coverage-'+group.replace('_','-')+'.json')
    path.write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(result['passages'],occurrences,totals)


if __name__ == '__main__':
    main(list(map(Path,sys.argv[1:])))
