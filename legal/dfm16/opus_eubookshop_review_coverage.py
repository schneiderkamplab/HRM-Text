"""Reconcile publication-level notice evidence against every EUbookshop physical occurrence."""
from collections import Counter, defaultdict
import gzip
import re

import orjson

from build import HERE, load, require, sha


def main():
    origins = HERE/'opus-document-origins.json.gz'
    notices = HERE/'opus-eubookshop-notice-candidates.json.gz'
    docs = orjson.loads(gzip.open(origins).read())['corpora']['EUbookshop']
    candidates = orjson.loads(gzip.open(notices).read())
    require(candidates['document_sha256']==sha(origins),'origin register differs')
    inputs = {p.name:sha(p) for p in (origins,notices)}
    verified = {}
    seen_intervals = []
    for stem in ('bilingual','supplementary','dated-danish','editorial'):
        path = HERE/('opus-eubookshop-'+stem+'-scope.json.gz')
        inputs[path.name]=sha(path)
        scope=orjson.loads(gzip.open(path).read())
        require(scope['origins_sha256']==sha(origins),'unmatched scope')
        weights=Counter()
        for loc,doc,a,b,x,y in scope['ranges']:
            weights[doc]+=y-x
            seen_intervals.append((x,y))
        for doc,weight in weights.items():
            require(doc not in verified and weight==sum(v['tokens'][doc] for v in docs['physical_by_document'].values()),
                    'publication coverage differs')
            verified[doc]=stem
    seen_intervals.sort()
    require(all(a[1]<=b[0] for a,b in zip(seen_intervals,seen_intervals[1:])),'physical scopes overlap')
    patterns={
        'en':re.compile(r'except for commercial purposes',re.I),
        'da':re.compile(r'(?:ikke|undtagen) (?:til|i) kommerciel(?:le|t) (?:formål|formal|øjemed|brug)|ikke sker i kommercielt øjemed',re.I),
    }
    groups=defaultdict(Counter)
    rows=[]
    for doc,pair in enumerate(docs['source_pairs']):
        hits=candidates['hits'].get(str(doc),[])
        matched=sorted({r['lang'] for r in hits if patterns[r['lang']].search(r['text'])})
        if doc in verified:
            status='verified_bilingual_imprint'
        elif matched:
            status='commercial_exception_candidate_'+'_'.join(matched)
        elif hits:
            status='other_notice_candidate'
        else:
            status='no_match_in_notice_scan'
        tokens=sum(v['tokens'][doc] for v in docs['physical_by_document'].values())
        examples=sum(v['rows'][doc] for v in docs['physical_by_document'].values())
        groups[status].update(pairs=1,examples=examples,tokens=tokens)
        rows.append(dict(document=doc,source_pair=pair,status=status,verified_scope=verified.get(doc),
                         matched_languages=matched,examples=examples,tokens=tokens))
    summary=load(HERE/'opus-source-summary.json')['sources']['EUbookshop']
    require(sum(v['tokens'] for v in groups.values())==summary['tokens'] and
            sum(v['examples'] for v in groups.values())==summary['rows'],'physical totals differ')
    result=dict(inputs=inputs,patterns={k:v.pattern for k,v in patterns.items()},groups=groups,documents=rows)
    with (HERE/'opus-eubookshop-review-coverage.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(result))
    print(dict(groups))


if __name__=='__main__':
    main()
