"""Count verified WikiHop token spans supported by an exact dated article witness."""
from collections import Counter
import gzip
import sys

import ijson
import orjson

from build import HERE, load, require, sha


def main(name):
    source = HERE/name
    hist = load(source)
    credits_file = HERE/'wikihop-physical-credit-candidates.json.gz'
    require(hist['credits_sha256']==sha(credits_file),'title catalogue differs')
    credits = orjson.loads(gzip.open(credits_file).read())['credits']
    selected = {h for h,r in credits.items() if r['kind']==hist['group']}
    attempted = set()
    revisions = {}
    seen = set()
    for title in hist['titles']:
        attempted.update(title['passages'])
        for h,positions in title.get('exact_locations',{}).items():
            if positions:
                oldid = title['oldid']
                revisions.setdefault(h,[]).append(dict(title=title['title'],page_id=title['page_id'],oldid=oldid,
                                                       url=f'https://en.wikipedia.org/wiki/Special:PermanentLink/{oldid}',
                                                       timestamp=title['timestamp'],paragraphs=positions))
    require(attempted==selected,'incomplete title review')
    slices = HERE/'wikihop-drqa-passage-tokens.json.gz'
    verifier = HERE/'wikihop-drqa-passage-verification.json'
    require(load(verifier)['slices_sha256']==sha(slices),'unverified passage index')
    totals = Counter()
    union = Counter()
    with gzip.open(slices) as f:
        for a,b,c,matches in ijson.items(f,'ranges.item'):
            marks = []
            for lo,hi,h in matches:
                if h not in selected:
                    continue
                seen.add(h)
                kind = 'dated_article_match' if h in revisions else 'no_dated_match'
                totals[kind+'_occurrences']+=1
                marks.extend(((lo,1,kind),(hi,-1,kind)))
            if marks:
                totals['examples']+=1
                active = Counter()
                last = a
                for pos,delta,kind in sorted(marks):
                    if pos>last:
                        group = '+'.join(sorted(k for k,n in active.items() if n))
                        if group:
                            union[group]+=pos-last
                    active[kind]+=delta
                    last = pos
                require(not any(active.values()),'slice mismatch')
    require(seen==selected and sum(union.values())==load(HERE/'wikihop-title-token-scope.json')['disjoint_token_totals'][hist['group']],
            'historical coverage mismatch')
    out = dict(source_sha256=sha(source),verification_sha256=sha(verifier),checked_passages=len(selected),
               passages_with_exact_revision=len(revisions),counts=totals,disjoint_tokens=union,revisions=revisions)
    target = source.with_name(source.stem+'-scope.json')
    target.write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(len(selected),len(revisions),totals,union)


if __name__ == '__main__':
    main(sys.argv[1])
