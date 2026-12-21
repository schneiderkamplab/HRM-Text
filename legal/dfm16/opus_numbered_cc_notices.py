"""Bind concordant numbered ELRC compilation notices to native storage ranges."""
from collections import Counter
import re

import orjson

from build import HERE, load, require, sha


def main():
    catalogue_file=HERE/'opus-elg-catalogue-join.json'
    physical_file=HERE/'opus-physical-sources.json'
    release_file=HERE/'opus-release-inventory.json'
    summary_file=HERE/'opus-source-summary.json'
    catalogue,physical,releases,summary=map(load,(catalogue_file,physical_file,release_file,summary_file))
    require(catalogue['release_sha256']==sha(release_file) and summary['physical_sha256']==sha(physical_file),
            'numbered corpus provenance differs')
    selected={}
    for name,entry in catalogue['records'].items():
        if entry['match']!='source identifier':
            continue
        distributions=entry['distributions']
        ids={identifier['value'] for d in distributions for l in d['licence_terms']
             for identifier in l['licence_identifier'] if identifier['licence_identifier_scheme'].endswith('/SPDX')}
        if len(ids)!=1:
            continue
        license_id,=ids
        src=summary['sources'][name]
        if not license_id.startswith('CC-') or src['readme_license_line'] not in (license_id,license_id*2):
            continue
        release=releases['corpora'][name]
        require(src['complete'] and release['archive_sha256']==src['archive_sha256'] and
                all(x['matches'] for x in release['streams'].values()),'source coverage differs')
        conditions=[d['attribution_text']['en'] for d in distributions if d.get('attribution_text')]
        selected[name]=dict(title=entry['title'],original=entry['original'],metadata=entry['detail'],license=license_id,
            archive=src['release_url'],archive_sha256=src['archive_sha256'],attributions=conditions,
            embedded_urls=sorted({u.rstrip('/.,') for t in conditions for u in re.findall(r'https?://[^\s)"]+',t)}),
            license_urls=sorted({u for d in distributions for l in d['licence_terms'] for u in l['licence_terms_url']}),
            readme=release['notices']['README'],rows=src['rows'],tokens=src['tokens'],ranges=[])
    for loc,record in physical['locators'].items():
        for r,n in zip(record['runs'],[*record['runs'][1:],[record['rows'],record['end'],None]],strict=True):
            if r[2] in selected:
                selected[r[2]]['ranges'].append([loc,r[0],n[0],r[1],n[1]])
    ranges=[]
    totals=Counter()
    for name,entry in selected.items():
        rows=entry['ranges']
        require(sum(b-a for _,a,b,_,_ in rows)==entry['rows'] and sum(y-x for _,_,_,x,y in rows)==entry['tokens'],
                'range total differs')
        ranges.extend((x,y) for _,_,_,x,y in rows)
        totals[entry['license']]+=entry['tokens']
    ranges.sort()
    require(all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:])),'source ranges overlap')
    out=dict(inputs={p.name:sha(p) for p in (catalogue_file,physical_file,release_file,summary_file)},
             backing=physical['backing'],totals=totals,corpora=selected)
    (HERE/'opus-numbered-cc-notices.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(len(selected),len(ranges),sum(totals.values()),totals)


if __name__=='__main__':
    main()
