"""Build attribution records for the exact aggregate witnesses, excluding EUIPO variants."""
from collections import defaultdict
from pathlib import Path
import sys
import unicodedata
import zipfile

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def row_at(parquet,index):
    for group in range(parquet.num_row_groups):
        count=parquet.metadata.row_group(group).num_rows
        if index<count:
            return parquet.read_row_group(group,columns=['instruction','response']).slice(index,1).to_pylist()[0]
        index-=count
    raise IndexError(index)


def norm(text):
    return ' '.join(unicodedata.normalize('NFKC',text).split())


def main(cache):
    paths=[HERE/name for name in ('opus-numbered-cc-notices.json','opus-cc-alias-coverage.json',
        'opus-aggregate-deposit-comparison.json','opus-euipo-physical-exceptions.json',
        'opus-euipo-release-comparison.json','opus-physical-sources.json','opus-source-summary.json')]
    grants,aliases,comparison,exceptions,variants,physical,summary=map(load,paths)
    records={}
    for name,alias in aliases['corpora'].items():
        evidence=comparison['records'][name]
        require(evidence['same_license_names'] and evidence['same_attribution_fields'],'deposit fields differ')
        records[name]=dict(numbered=alias['numbered'],ranges=alias['ranges'])
    for name,exception in exceptions['records'].items():
        archive=cache/(name+'-v1.zip')
        require(sha(archive)==variants['sources'][name],'archive changed')
        with zipfile.ZipFile(archive) as z:
            da,en=([s.decode().strip() for s in z.read(name+'.da-en.'+lang).splitlines()] for lang in ('da','en'))
        positions=variants['aggregate_rows_without_numbered_text' if name=='ELRC-EUIPO_2017' else 'numbered_rows_without_aggregate_text']
        seen=set()
        byloc=defaultdict(list)
        for loc,a,b,x,y in exception['exception_ranges']:
            family,filename=loc.split('__',1)
            parquet=pq.ParquetFile(DATA/'converted_sources'/family/filename)
            for i in range(a,b):
                row=row_at(parquet,i)
                prompt=row['instruction'].split('\n\n',1)[1]
                if family=='opus':
                    prompt=prompt.rsplit('\n\nSource: OPUS ',1)[0]
                pair=(prompt,row['response']) if 'Danish text to English' in row['instruction'].split('\n')[0] else (row['response'],prompt)
                matches=[j for j in positions if tuple(map(norm,pair))==(norm(da[j]),norm(en[j]))]
                require(len(matches)==1,'native exception text differs')
                seen.update(matches)
            byloc[loc].append((a,b,x,y))
        require(seen==set(positions),'unverified exception')
        if name!='ELRC-EUIPO_2017':
            continue
        ranges=[]
        for loc,shard in physical['locators'].items():
            for r,n in zip(shard['runs'],[*shard['runs'][1:],[shard['rows'],shard['end'],None]],strict=True):
                if r[2]!=name:
                    continue
                a,x=r[:2]
                for left,right,start,end in sorted(byloc[loc]):
                    if a<left:
                        ranges.append([loc,a,left,x,start])
                    a,x=right,end
                if a<n[0]:
                    ranges.append([loc,a,n[0],x,n[1]])
        require(sum(y-x for _,_,_,x,y in ranges)==exception['witnessed_tokens'],'EUIPO witness total differs')
        records[name]=dict(numbered='ELRC-2013-EUIPO_2017',ranges=ranges)
    for name,row in records.items():
        grant=grants['corpora'][row['numbered']]
        row.update(license=grant['license'],license_urls=grant['license_urls'],attributions=grant['attributions'],
                   original=grant['original'],metadata=grant['metadata'],archive=summary['sources'][name]['release_url'],
                   archive_sha256=summary['sources'][name]['archive_sha256'],tokens=sum(y-x for _,_,_,x,y in row['ranges']))
    out=dict(inputs={p.name:sha(p) for p in paths},backing=physical['backing'],corpora=records)
    (HERE/'opus-aggregate-cc-notices.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print(len(records),sum(v['tokens'] for v in records.values()))


if __name__=='__main__':
    main(Path(sys.argv[1]))
