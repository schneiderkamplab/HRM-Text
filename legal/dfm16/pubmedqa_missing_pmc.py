"""Resolve missing Europe PMC identifiers against NLM's mapping and version-one metadata."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from time import sleep

import requests

from build import HERE, load, require, sha, write_rows


def records(path):
    with gzip.open(path) as stream:
        return list(map(json.loads,stream))


def check(pair):
    search, ids = pair
    pmid = search['article_id']
    official, = ids['records']
    pmcid = official['PMCID']
    require(not search['metadata']['pmcid'] and int(official['PMID'])==pmid,'unexpected identifier discrepancy')
    doi = search['metadata']['doi']
    same_doi = bool(doi and doi.casefold()==official['DOI'].casefold())
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/metadata/{pmcid}.1.json'
    for attempt in range(4):
        try:
            response=requests.get(url,timeout=25)
            if response.status_code not in (403,404):
                response.raise_for_status()
            break
        except requests.RequestException:
            if attempt==3:
                raise
            sleep(2**attempt)
    row=dict(pmid=pmid,pmcid=pmcid,doi=doi,doi_agrees=same_doi,metadata_url=url,
             http_status=response.status_code,retained_tokens=ids['retained_tokens'])
    if response.ok:
        data=response.json()
        identity = data['pmid']==pmid and data['pmcid']==pmcid and data['version']==1
        row.update(identifiers_agree=identity,metadata_sha256=hashlib.sha256(response.content).hexdigest(),
                   returned_pmid=data['pmid'],license_code=data['license_code'],is_retracted=data['is_retracted'],
                   xml_url=data['xml_url'])
    return row


def main():
    source=HERE/'pubmedqa-pmc-ids.jsonl.gz'
    search=HERE/'pubmedqa-europepmc.jsonl.gz'
    require(sha(source)==load(HERE/'pubmedqa-pmc.json')['matches_sha256'] and
            sha(search)==load(HERE/'pubmedqa-europepmc.json')['records_sha256'],'input changed')
    ids={r['pmid']:r for r in records(source)}
    pairs=[(r,ids[r['article_id']]) for r in records(search) if r['classification']=='article_id_disagreement']
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows=list(pool.map(check,pairs))
    out=HERE/'pubmedqa-missing-pmc.jsonl.gz'
    write_rows(out,rows)
    print(json.dumps(dict(records_sha256=sha(out),reviewed=len(rows),doi_agrees=sum(r['doi_agrees'] for r in rows),
                          version_one_http_status=Counter(r['http_status'] for r in rows),
                          agrees=sum(r.get('identifiers_agree',False) for r in rows),
                          license_codes=Counter(r['license_code'] for r in rows if r.get('identifiers_agree')),
                          retracted=[r['pmid'] for r in rows if r.get('identifiers_agree') and r['is_retracted']]),
                     indent=2))


if __name__=='__main__':
    main()
