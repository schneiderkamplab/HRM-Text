"""Credit unique 2014 witnesses using verified archive modification timestamps."""
import gzip
import numpy as np
import orjson

from build import HERE, load, require, sha
from opus_europarl_test_quarter import physical_ranges


def main():
    names=['opus-dgt-attribution-all.json.gz','opus-document-origins.json.gz','opus-dgt-2014-archive-dates.json',
           'opus-dgt-partial-documents.json.gz','opus-dgt-partial-notice.json.gz','opus-dgt-scoped-notice.json.gz',
           'opus-dgt-database-notice.json.gz']
    paths=[HERE/n for n in names]
    audit,origins,dates,partial,extra,base,database=[orjson.loads(gzip.open(p).read()) if p.suffix=='.gz' else load(p) for p in paths]
    docs=origins['corpora']['DGT']
    src=load(HERE/'opus-source-summary.json')['sources']['DGT']
    mask=np.zeros(src['acquired_pairs'],dtype=bool)
    for (lo,doc),end in zip(docs['release_row_runs'],[r[0] for r in docs['release_row_runs'][1:]]+[len(mask)],strict=True):
        row=audit['documents'][str(doc)]
        if row['status']=='distribution_update_unverified':
            h,=row['matches']
            require(h['volume'] in dates['volumes'] and h['distributions'][0]['license']['id']=='COM_REUSE','unexpected distribution')
            mask[lo:end]=True
    ranges=physical_ranges(mask,src,HERE/'opus-physical-sources.json',HERE/'opus-acquisition-check.json','DGT')
    for row in partial['documents'].values():
        if not row['modified']:
            require(row['volume'] in dates['volumes'],'unverified partial volume date')
    ranges+=partial['groups']['other_text_match']['ranges']+extra['edit_groups']['undated']['ranges']
    ranges.sort(key=lambda r:r[3])
    merged=sorted(ranges+base['ranges']+extra['ranges']+database['ranges'],key=lambda r:r[3])
    require(all(a[4]<=b[3] for a,b in zip(merged,merged[1:])),'DGT scopes overlap')
    total=sum(y-x for _,_,_,x,y in ranges)
    require(sum(y-x for _,_,_,x,y in merged)==src['tokens']-audit['groups']['source_release_ambiguous']['tokens'],'DGT union differs')
    out=dict(inputs={p.name:sha(p) for p in paths},credit=base['credit'],volumes=dates['volumes'],
             transformations=extra['transformations'],ranges=ranges,tokens=total,examples=sum(b-a for _,a,b,_,_ in ranges))
    with (HERE/'opus-dgt-2014-notice.json.gz').open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print(len(ranges),out['examples'],total)


if __name__=='__main__':
    main()
