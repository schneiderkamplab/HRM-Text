"""Join verified DGT text comparisons to Commission distribution dates and credit requirements."""
import argparse
from collections import Counter, defaultdict
import gzip

import orjson

from build import HERE, load, require, sha


def compressed(path):
    with gzip.open(path) as f:
        return orjson.loads(f.read())


def main(ambiguous):
    tag='ambiguous' if ambiguous else 'all'
    strict_file=HERE/('opus-dgt-tmx-'+tag+'.json.gz')
    normalized_file=HERE/('opus-dgt-tmx-'+tag+'-whitespace.json.gz')
    directory_file=HERE/'opus-dgt-volume-directories.json.gz'
    origins_file=HERE/'opus-document-origins.json.gz'
    catalogue_file=HERE/'opus-dgt-commission-distributions.json'
    terms_file=HERE/'opus-eu-publication-terms.json'
    strict,normalized,directory,origins=map(compressed,(strict_file,normalized_file,directory_file,origins_file))
    catalogue=load(catalogue_file)
    docs=origins['corpora']['DGT']
    require(strict['directory_sha256']==normalized['directory_sha256']==sha(directory_file) and
            strict['opus_sha256']==normalized['opus_sha256']==docs['release_sha256'] and
            directory['origins_sha256']==sha(origins_file),'unbound DGT comparisons')
    ids={str(i) for i,h in enumerate(directory['document_volume_members']) if not ambiguous or len(h)>1}
    require(ids==set(strict['documents'])==set(normalized['documents']),'incomplete comparison')
    rows={}
    groups=defaultdict(Counter)
    for k in sorted(ids,key=int):
        doc=int(k)
        a,b=strict['documents'][k],normalized['documents'][k]
        require(a['rows']==b['rows'] and len(a['candidates'])==len(directory['document_volume_members'][doc]),'row counts differ')
        hits=[]
        for x,y,coord in zip(a['candidates'],b['candidates'],directory['document_volume_members'][doc],strict=True):
            require([x['volume'],x['member']]==[y['volume'],y['member']]==coord and x['sha256']==y['sha256'],
                    'compared different source members')
            if not y.get('same_order'):
                require(not x.get('same_order'),'strict match failed whitespace comparison')
                continue
            vol=directory['volumes'][x['volume']]
            ds=catalogue['volumes'][vol['url']]
            hits.append(dict(volume=vol['url'],member=vol['members'][x['member']][0],sha256=x['sha256'],
                             strict=x.get('same_order',False),distributions=ds))
        if not hits:
            status='full_text_unverified'
        elif len(hits)>1:
            status='source_release_ambiguous'
        else:
            ds=hits[0]['distributions']
            if len(ds)!=1 or not ds[0]['modified']:
                status='distribution_update_unverified'
            elif not ds[0]['license'] or ds[0]['license']['id']!='COM_REUSE':
                status='distribution_license_unverified'
            else:
                status='dated_licensed_text_match'
        tokens=sum(v['tokens'][doc] for v in docs['physical_by_document'].values())
        groups[status].update(documents=1,tokens=tokens,alignment_pairs=a['rows'])
        rows[k]=dict(source_pair=docs['source_pairs'][doc],status=status,tokens=tokens,matches=hits)
    out=dict(inputs={p.name:sha(p) for p in (strict_file,normalized_file,directory_file,origins_file,catalogue_file,terms_file)},
             source_credit=load(terms_file)['DGT'],groups=groups,documents=rows)
    with (HERE/('opus-dgt-attribution-'+tag+'.json.gz')).open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print(dict(groups))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ambiguous',action='store_true')
    main(p.parse_args().ambiguous)
