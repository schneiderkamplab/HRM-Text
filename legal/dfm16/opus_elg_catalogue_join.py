"""Find ELG deposits by title and verify original ELRC identifiers against OPUS."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import re

import orjson
import requests

from build import HERE, load, sha


def fetch(url,**params):
    response=requests.get(url,params=params,timeout=25)
    response.raise_for_status()
    return response.json(),hashlib.sha256(response.content).hexdigest()


def inspect(item):
    name,entry=item
    readme=entry['notices']['README']
    ids=set(re.findall(r'/([a-f0-9]{64})/',readme))
    title=readme.split('is a public data set')[0].strip().splitlines()[-2].strip()
    results,_=fetch('https://live.european-language-grid.eu/catalogue_backend/api/registry/search/',search=title)
    for result in results['results']:
        if result['source']!='ELRC-SHARE':
            continue
        detail,h=fetch(result['detail'])
        ent=detail['described_entity']
        original=detail.get('source_metadata_record') or {}
        identifiers=original.get('metadata_record_identifier') or []
        if isinstance(identifiers,dict):
            identifiers=[identifiers]
        links=[r['value'] for r in identifiers]
        matched=any(url.rstrip('/').split('/')[-1] in ids for url in links)
        if not matched and (ids or result['resource_name'].strip().casefold()!=title.casefold()):
            continue
        corpus=ent['lr_subclass']
        return name,dict(match='source identifier' if matched else 'exact title only',title=title,
                         detail=result['detail'],sha256=h,original=links,has_data=result['has_data'],
                         ipr_holder=ent.get('ipr_holder'),distributions=[{k:d.get(k) for k in
                         ('download_location','attribution_text','copyright_statement','distribution_rights_holder',
                          'licence_terms','distribution_text_feature')} for d in corpus.get('dataset_distribution',[])])
    return name,dict(match='no verified result in first search page',title=title)


def main():
    release_file=HERE/'opus-release-inventory.json'
    releases=load(release_file)['corpora']
    with ThreadPoolExecutor(max_workers=5) as pool:
        records=dict(pool.map(inspect,[(k,v) for k,v in releases.items() if re.match(r'ELRC-\d',k)]))
    (HERE/'opus-elg-catalogue-join.json').write_bytes(orjson.dumps(dict(release_sha256=sha(release_file),
            records=records),option=orjson.OPT_INDENT_2))
    from collections import Counter
    print(Counter(r['match'] for r in records.values()))


if __name__=='__main__':
    main()
