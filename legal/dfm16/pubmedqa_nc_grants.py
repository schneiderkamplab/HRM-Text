"""Verify noncommercial wording in the publisher license paragraphs for matched PMC articles."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from lxml import etree

from build import HERE, load, require, sha, write_rows
from pubmedqa_cloud_terms import article_front

CC_PATH=re.compile(r'/licenses/by-nc(?:-nd|-sa)?/[1-4]\.0(?:/[a-z]{2})?/?$|/licenses/by-nc(?:-nd|-sa)?/2\.5(?:/[a-z]{2})?/?$')


def grant_url(row):
    if not row.get('identity_verified') or not row.get('matched_sections') or len(row['licenses'])!=1:
        return None
    paths={urlparse(u).path.rstrip('/').removesuffix('/legalcode') for u in row['licenses'][0]['links']}
    if len(paths)!=1:
        return None
    path=paths.pop()
    return 'https://creativecommons.org'+path+'/' if CC_PATH.fullmatch(path) else None


def read_grant(row,cache):
    target=cache/(row['version']+'.json')
    if target.exists():
        saved=load(target)
        require(saved['front_sha256']==row['front_sha256'],'cached article changed')
        return saved
    status,front=article_front(row['url'])
    require(status==200 and front and hashlib.sha256(front).hexdigest()==row['front_sha256'],'versioned article changed')
    parser=etree.XMLPullParser(events=('end',),tag='article-meta',resolve_entities=False,no_network=True)
    parser.feed(front)
    _,meta=next(parser.read_events())
    node,=meta.findall('permissions/license')
    paragraphs=' '.join(' '.join(p.itertext()) for p in node.findall('license-p'))
    words=' '.join(paragraphs.split()).casefold()
    names_cc='creative commons' in words
    names_nc=bool(re.search(r'non[\s\-‐‑–]?commercial',words))
    names_grant=bool(re.search(r'\b(licen[cs]e[d]?|distributed|permi(?:ts|tted)|terms)\b',words))
    result=dict(pmid=row['pmid'],version=row['version'],front_sha256=row['front_sha256'],grant=grant_url(row),
                url=row['url'],matched_sections=row['matched_sections'],total_sections=row['total_sections'],
                literal_cc_name=names_cc,noncommercial_wording=names_nc,grant_language=names_grant,
                publisher_paragraph_sha256=hashlib.sha256(paragraphs.encode()).hexdigest(),
                verified=names_cc and names_nc and names_grant)
    tmp=target.with_suffix('.tmp')
    tmp.write_text(json.dumps(result))
    tmp.replace(target)
    return result


def main(cache,batches):
    cache.mkdir(parents=True,exist_ok=True)
    if batches:
        paths=sorted(batches.glob('*.jsonl.gz'))
    else:
        source=HERE/'pubmedqa-cloud-terms.jsonl.gz'
        require(sha(source)==load(HERE/'pubmedqa-cloud-terms.json')['records_sha256'],'survey changed')
        paths=[source]
    candidates=[]
    for path in paths:
        with gzip.open(path) as f:
            candidates.extend(r for r in map(json.loads,f) if grant_url(r))
    with ThreadPoolExecutor(max_workers=12) as pool:
        results=list(pool.map(lambda row:read_grant(row,cache),candidates))
    if batches:
        print(len(results))
        return
    out=HERE/'pubmedqa-nc-grants.jsonl.gz'
    write_rows(out,results)
    print(json.dumps(dict(records_sha256=sha(out),source_sha256=sha(source),checked=len(results),
                          verified=sum(r['verified'] for r in results),
                          verified_by_grant=Counter(r['grant'] for r in results if r['verified'])),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('--prefetch-batches',type=Path)
    args=parser.parse_args()
    main(args.cache,args.prefetch_batches)
