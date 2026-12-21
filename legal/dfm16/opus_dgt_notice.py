"""Generate dated European Commission attribution and reconcile physical scope."""
from collections import Counter
import gzip

import numpy as np
import orjson

from build import HERE, load, require, sha
from opus_europarl_test_quarter import physical_ranges


def main(database_terms=False):
    joined=HERE/'opus-dgt-attribution-all.json.gz'
    origins=HERE/'opus-document-origins.json.gz'
    physical=HERE/'opus-physical-sources.json'
    acquisition=HERE/'opus-acquisition-check.json'
    summary=HERE/'opus-source-summary.json'
    audit=orjson.loads(gzip.open(joined).read())
    source=orjson.loads(gzip.open(origins).read())
    require(audit['inputs'][origins.name]==sha(origins) and source['physical_sha256']==sha(physical) and
            source['acquisition_sha256']==sha(acquisition),'DGT physical evidence differs')
    src=load(summary)['sources']['DGT']
    docs=source['corpora']['DGT']
    mask=np.zeros(src['acquired_pairs'],dtype=bool)
    expected=Counter()
    volumes={}
    status='distribution_license_unverified' if database_terms else 'dated_licensed_text_match'
    for (a,doc),b in zip(docs['release_row_runs'],[r[0] for r in docs['release_row_runs'][1:]]+[len(mask)],strict=True):
        row=audit['documents'][str(doc)]
        if row['status']!=status:
            continue
        match,=row['matches']
        dist,=match['distributions']
        require(dist['modified'],'missing distribution update')
        if database_terms:
            require(dist['license'] is None and match['volume']=='https://wt-public.emm4u.eu/Resources/DGT-TM-2011/Vol_2004_2.zip',
                    'unexpected distribution for database-wide grant')
            license_url='http://data.europa.eu/eli/dec/2011/833/oj'
        else:
            require(dist['license']['id']=='COM_REUSE','missing distribution licence')
            license_url=dist['license']['resource']
        url=match['volume']
        notice=dict(updated=dist['modified'],license=license_url,distribution_id=dist['id'])
        require(volumes.setdefault(url,notice)==notice,'conflicting volume attribution')
        mask[a:b]=True
        for family,v in docs['physical_by_document'].items():
            expected[family,'examples']+=v['rows'][doc]
            expected[family,'tokens']+=v['tokens'][doc]
    ranges=physical_ranges(mask,src,physical,acquisition,'DGT')
    actual=Counter()
    for loc,a,b,x,y in ranges:
        family=loc.split('__',1)[0]
        actual[family,'examples']+=b-a
        actual[family,'tokens']+=y-x
    require(actual==expected and mask.sum()==audit['groups'][status]['alignment_pairs'],
            'DGT stored coverage differs')
    out=dict(inputs={p.name:sha(p) for p in (joined,origins,physical,acquisition,summary)},
             credit=audit['source_credit'],volumes=volumes,source_archive=src['release_url'],
             transformations='OPUS aligned Danish and English translation units. Stored examples prompt translation in either direction and are tokenized. The repaired conversion also filters and normalizes text.',
             ranges=ranges,examples=sum(r[2]-r[1] for r in ranges),tokens=sum(r[4]-r[3] for r in ranges))
    filename='opus-dgt-scoped-notice.json.gz'
    if database_terms:
        filename='opus-dgt-database-notice.json.gz'
        out['license_basis']='JRC DGT-TM Conditions for Use, section I; the same page lists Vol_2004_2.zip under the 2011 release. The distribution-specific licence field is empty.'
    with (HERE/filename).open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print(len(volumes),len(ranges),out['examples'],out['tokens'])


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database-terms',action='store_true')
    main(parser.parse_args().database_terms)
