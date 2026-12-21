"""Reconcile Europe PMC core metadata against the frozen PubMedQA identifier join."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import time

import requests

from build import HERE, load, require, sha, write_rows

URL = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'


def fetch(ids, cache):
    path = cache/f'{ids[0]}-{ids[-1]}.json'
    if path.exists():
        result = load(path)
        require(result['requested']==ids, 'cached batch mismatch')
        return result['records']
    query = 'SRC:MED AND EXT_ID:('+' OR '.join(map(str,ids))+')'
    for attempt in range(5):
        try:
            response = requests.get(URL,params=dict(query=query,format='json',resultType='core',
                                                    pageSize=len(ids)),timeout=100)
            response.raise_for_status()
            payload = response.json()
            records = payload['resultList']['result']
            require(len(records)==payload['hitCount'], 'incomplete search page')
            break
        except (requests.RequestException, ValueError):
            if attempt==4:
                raise
            time.sleep(2**attempt)
    selected = []
    seen = set()
    for rec in records:
        pmid = int(rec['id'])
        require(pmid in ids and pmid not in seen and rec['source']=='MED','unexpected search result')
        seen.add(pmid)
        selected.append(dict(pmid=pmid,pmcid=rec.get('pmcid'),doi=rec.get('doi'),
                             license=rec.get('license'),open_access=rec.get('isOpenAccess')))
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(requested=ids,records=selected)))
    tmp.replace(path)
    return selected


def main(cache):
    cache.mkdir(parents=True,exist_ok=True)
    source = HERE/'pubmedqa-pmc-ids.jsonl.gz'
    require(sha(source)==load(HERE/'pubmedqa-pmc.json')['matches_sha256'],'identifier table changed')
    with gzip.open(source) as stream:
        expected = {r['pmid']:r for r in map(json.loads,stream)}
    ids = sorted(expected)
    batches = [ids[i:i+200] for i in range(0,len(ids),200)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = {r['pmid']:r for batch in pool.map(lambda x: fetch(x,cache),batches) for r in batch}
    rows = []
    counts,tokens = Counter(),Counter()
    for pmid,entry in expected.items():
        rec = results.get(pmid,{})
        if not rec:
            status = 'missing_record'
        elif rec['pmcid'] not in {x['PMCID'] for x in entry['records']}:
            status = 'article_id_disagreement'
        else:
            status = rec['license'] or 'no_license_field'
        counts[status] += 1
        tokens[status] += entry['retained_tokens']
        rows.append(dict(article_id=pmid,metadata=rec,classification=status))
    out = HERE/'pubmedqa-europepmc.jsonl.gz'
    write_rows(out,rows)
    print(json.dumps(dict(endpoint=URL,identifier_sha256=sha(source),records_sha256=sha(out),
                          requested=len(ids),returned=len(results),articles=counts,tokens=tokens),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    main(parser.parse_args().cache)
