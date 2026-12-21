"""Credit verified DGT fragments and describe every non-whitespace edit in the dated scope."""
import gzip

import numpy as np
import orjson

from build import HERE, load, require, sha
from opus_europarl_test_quarter import physical_ranges


def main():
    partial_file=HERE/'opus-dgt-partial-documents.json.gz'
    base_file=HERE/'opus-dgt-scoped-notice.json.gz'
    catalogue_file=HERE/'opus-dgt-commission-distributions.json'
    partial,base=(orjson.loads(gzip.open(p).read()) for p in (partial_file,base_file))
    catalogue=load(catalogue_file)['volumes']
    require(partial['attribution_sha256']==base['inputs']['opus-dgt-attribution-all.json.gz'],'different provenance')
    src=load(HERE/'opus-source-summary.json')['sources']['DGT']
    masks={k:np.zeros(src['acquired_pairs'],dtype=bool) for k in ('dated','undated')}
    edits={}
    volumes={}
    for doc,record in partial['documents'].items():
        url=record['volume']
        distribution,=catalogue[url]
        require(distribution['license']['id']=='COM_REUSE' and distribution['modified']==record['modified'],'source terms differ')
        dated=bool(distribution['modified'])
        if dated:
            volumes[url]=base['volumes'][url]
        for diff in record['differences']:
            op,tmx=diff['opus'],diff['tmx']
            methods=[mode for mode,old,new in [('remove_bracketed_and','[and]',''),('replace_vertical_bar','|','_')]
                     if all(a.split()==b.replace(old,new).split() for a,b in zip(op,tmx,strict=True))]
            require(len(methods)==1,'unexplained edit')
            row=diff['release_row']
            masks['dated' if dated else 'undated'][row]=True
            edits[str(row)]=dict(document=doc,method=methods[0],source_unit=diff['source_row'],dated=dated)
    groups={}
    for k,mask in masks.items():
        ranges=physical_ranges(mask,src,HERE/'opus-physical-sources.json',HERE/'opus-acquisition-check.json','DGT')
        groups[k]=dict(ranges=ranges,pairs=int(mask.sum()),tokens=sum(y-x for _,_,_,x,y in ranges))
    require(sum(v['tokens'] for v in groups.values())==partial['groups']['text_differs']['tokens'],'edit totals differ')
    verified=sorted(partial['groups']['dated_text_match']['ranges']+groups['dated']['ranges'],key=lambda r:r[3])
    all_ranges=sorted(base['ranges']+verified,key=lambda r:r[3])
    require(all(a[4]<=b[3] for a,b in zip(all_ranges,all_ranges[1:])),'overlapping notices')
    out=dict(inputs={p.name:sha(p) for p in (partial_file,base_file,catalogue_file)},credit=base['credit'],volumes=volumes,
             transformations=base['transformations']+' Some OPUS translation units remove literal bracketed and markers or replace vertical bars with underscores. The edit register identifies the affected release rows.',
             edit_register=edits,edit_groups=groups,ranges=verified,tokens=sum(y-x for _,_,_,x,y in verified),
             examples=sum(b-a for _,a,b,_,_ in verified))
    with (HERE/'opus-dgt-partial-notice.json.gz').open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print({k:(v['pairs'],v['tokens']) for k,v in groups.items()},out['tokens'],out['examples'])


if __name__=='__main__':
    main()
