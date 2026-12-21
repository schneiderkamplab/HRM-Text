"""Count unresolved title choices in retained WikiHop examples and preserve credit candidates."""
from collections import Counter
import gzip
import unicodedata
from urllib.parse import quote

import orjson

from build import HERE,require,sha
from miromind_query_origins import read


def main():
    positions = 'wikihop-drqa-title-positions.json.gz'
    native = 'wikihop-drqa-physical-passages.json.gz'
    p = read(positions)
    records = read(native)
    require(records['catalogue_sha256']==p['catalogue_sha256'],'different title catalogues')
    categories = Counter()
    examples = Counter()
    credits = {}
    seen = set()
    for a,b,c,docs in records['ranges']:
        require(a not in seen and a<b<c,'duplicate or invalid physical row')
        seen.add(a)
        kinds = set()
        for h in docs:
            if h not in credits:
                refs = p['matches'][h]
                titles = sorted({unicodedata.normalize('NFC',r[2]) for r in refs})
                opening = sorted({unicodedata.normalize('NFC',r[2]) for r in refs if 0 in r[3]})
                kind = 'multiple_opening_titles' if len(opening)>1 else 'single_opening_title' if opening else 'no_opening_title'
                urls = {t:'https://en.wikipedia.org/wiki/'+quote(t.replace(' ','_'),safe='') for t in titles}
                credits[h] = dict(kind=kind,opening=opening,title_urls=urls)
                categories[kind] += 1
            kinds.add(credits[h]['kind'])
        group = '+'.join(sorted(kinds))
        examples[group] += 1
    require(len(seen)==records['summary']['examples'],'incomplete physical coverage')
    dst = HERE/'wikihop-physical-credit-candidates.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(positions_sha256=sha(HERE/positions),native_sha256=sha(HERE/native),
             distinct_passages=categories,examples=examples,credits=credits,
             url_basis='Title-derived English Wikipedia article links; historical revision and contributor list require separate verification.')))
    tmp.replace(dst)
    print(categories,examples)


if __name__=='__main__':
    main()
