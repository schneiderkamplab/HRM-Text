"""Read PMC version-one article front matter and match PubMedQA abstract sections."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re
from threading import local
import time

from lxml import etree
import pyarrow.parquet as pq
import requests

from build import HERE, ROOT, load, require, sha, write_rows
from pubmedqa_article_terms import normalized

CLIENT=local()
END=b'</article-meta>'


def article_front(url):
    if not hasattr(CLIENT,'session'):
        CLIENT.session=requests.Session()
    for attempt in range(5):
        try:
            with CLIENT.session.get(url,stream=True,timeout=(8,30)) as response:
                if response.status_code in (403,404):
                    return response.status_code,None
                response.raise_for_status()
                data=bytearray()
                for chunk in response.iter_content(16384):
                    offset=max(0,len(data)-len(END)+1)
                    data.extend(chunk)
                    i=data.find(END,offset)
                    if i>=0:
                        return response.status_code,bytes(data[:i+len(END)])
                return response.status_code,None
        except requests.RequestException:
            if attempt==4:
                raise
            time.sleep(2**attempt)


def check(record, sections):
    pmid=record['pmid']
    official,=record['records']
    version=official['PMCID']+'.1'
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/{version}/{version}.xml'
    status,front=article_front(url)
    result=dict(pmid=pmid,version=version,url=url,status=status)
    if front is None:
        return result
    result['front_sha256']=hashlib.sha256(front).hexdigest()
    parser=etree.XMLPullParser(events=('end',),tag='article-meta',resolve_entities=False,no_network=True)
    parser.feed(front)
    nodes=[element for _,element in parser.read_events()]
    if not nodes:
        return result
    meta,=nodes
    identifiers={e.get('pub-id-type'):e.text for e in meta.findall('article-id')}
    result['identity_verified']=(identifiers.get('pmid')==str(pmid) and identifiers.get('pmcid-ver')==version)
    if not result['identity_verified']:
        return result
    abstracts=[normalized(''.join(a.itertext())) for a in meta.findall('abstract')]
    result['matched_sections']=sum(any(s and s in a for a in abstracts) for s in sections)
    result['total_sections']=len(sections)
    licenses=[]
    for node in meta.findall('permissions/license'):
        urls=set()
        for item in node.iter():
            for value in [*item.attrib.values(),item.text or '']:
                urls.update(re.findall(r'https?://creativecommons\.org/[^\s<>)]+',value))
        licenses.append(dict(links=sorted(urls),statement_sha256=hashlib.sha256(''.join(node.itertext()).encode()).hexdigest()))
    result['licenses']=licenses
    return result


def main(cache):
    cache.mkdir(parents=True,exist_ok=True)
    index=HERE/'pubmedqa-pmc-ids.jsonl.gz'
    require(sha(index)==load(HERE/'pubmedqa-pmc.json')['matches_sha256'],'input changed')
    with gzip.open(index) as stream:
        articles=list(map(json.loads,stream))
    wanted={r['pmid'] for r in articles}
    source=next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources'] if s['repo_id']=='qiaojin/PubMedQA')
    sections={}
    for entry in source['files']:
        path=Path(source['local_snapshot'])/entry['path']
        require(sha(path)==entry['sha256'],'acquisition mismatch')
        for batch in pq.ParquetFile(path).iter_batches(batch_size=1024,columns=['pubid','context']):
            for r in batch.to_pylist():
                if r['pubid'] in wanted:
                    sections[r['pubid']]=[normalized(s) for s in r['context']['contexts']]
    require(set(sections)==wanted,'missing acquired abstract')
    with ThreadPoolExecutor(max_workers=12) as pool:
        for i in range(0,len(articles),200):
            batch=articles[i:i+200]
            dest=cache/f'{i:06}.jsonl.gz'
            if dest.exists():
                with gzip.open(dest) as f:
                    require([r['pmid'] for r in map(json.loads,f)]==[a['pmid'] for a in batch],'cached batch mismatch')
                continue
            rows=pool.map(lambda a:check(a,sections[a['pmid']]),batch)
            tmp=dest.with_suffix('.tmp')
            write_rows(tmp,rows)
            tmp.replace(dest)
    def all_rows():
        for path in sorted(cache.glob('*.jsonl.gz')):
            with gzip.open(path) as f:
                yield from map(json.loads,f)
    out=HERE/'pubmedqa-cloud-terms.jsonl.gz'
    write_rows(out,all_rows())
    counts=Counter(r['status'] for r in all_rows())
    require(sum(counts.values())==len(articles),'incomplete survey')
    print(json.dumps(dict(records_sha256=sha(out),source_sha256=sha(index),status=counts,
                          matched_articles=sum(bool(r.get('matched_sections')) for r in all_rows())),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    main(parser.parse_args().cache)
