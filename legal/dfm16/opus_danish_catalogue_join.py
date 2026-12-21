"""Join verified numbered OPUS releases to Danish catalogue distribution identifiers."""
from collections import Counter
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import orjson

from build import HERE, load, require, sha


def main(snapshot):
    registry = load(snapshot)['result']
    require(registry['count']==len(registry['results']),'incomplete catalogue response')
    releases = HERE/'opus-release-inventory.json'
    summary = HERE/'opus-source-summary.json'
    sources = load(summary)['sources']
    rows={}
    for name,release in load(releases)['corpora'].items():
        if not re.match(r'ELRC-\d',name):
            continue
        require(sources[name]['complete'] and sources[name]['archive_sha256']==release['archive_sha256'],
                'unverified numbered edition')
        readme=release['notices']['README']
        ids=set(re.findall(r'(?:elrc-share\.eu/repository/browse/[^\s<>]+/)([a-f0-9]{64})/',readme,re.I))
        matches=[]
        for package in registry['results']:
            urls=[r['url'] for r in package['resources'] if urlparse(r['url']).hostname in ('elrc-share.eu','www.elrc-share.eu')
                  and urlparse(r['url']).path.rstrip('/').split('/')[-1] in ids]
            if urls:
                matches.append(dict(catalogue='https://sprogteknologi.dk/dataset/'+package['name'],
                                    identifier=package['id'],updated=package['metadata_modified'],
                                    license_id=package['license_id'],license_url=package.get('license_url'),
                                    notes=package['notes'],matched_distributions=urls))
        rows[name]=dict(tokens=sources[name]['tokens'],archive_sha256=release['archive_sha256'],
                        readme_license=sources[name]['readme_license_line'],catalogue=matches)
    totals=Counter()
    for row in rows.values():
        if row['catalogue']:
            totals.update(releases=1,tokens=row['tokens'])
    out=dict(catalogue_url='https://sprogteknologi.dk/api/3/action/package_search?rows=1000',
             catalogue_response_sha256=sha(snapshot),catalogue_records=registry['count'],inputs={p.name:sha(p) for p in (releases,summary)},
             totals=totals,numbered_releases=rows)
    (HERE/'opus-danish-catalogue-join.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(len(rows),dict(totals))
    for k in ('ELRC-1062-rigsrevisionen.dk','ELRC-4248-NTEU_TierA'):
        print(k,rows[k]['tokens'],rows[k]['readme_license'],len(rows[k]['catalogue']))


if __name__=='__main__':
    main(Path(sys.argv[1]))
