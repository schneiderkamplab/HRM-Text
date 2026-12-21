"""Verify numbered noncommercial OPUS releases against both directional legacy translation fields."""
from pathlib import Path
from hashlib import file_digest
from itertools import chain
import re
import sys
import zipfile

import orjson
import pyarrow.parquet as pq
import requests

from build import DATA,HERE,load,require,sha
from opus_emea_identity import read_pairs


def main(api,cache):
    screening = HERE/'opus-noncommercial-candidates.json'
    physical_file = HERE/'opus-physical-sources.json'
    candidates = load(screening)
    require(sha(physical_file)==candidates['physical_sha256'],'physical scope changed')
    physical=load(physical_file)['locators']['opus__opus_da_en.parquet']
    source=DATA/'converted_sources/opus/opus_da_en.parquet'
    require(sha(source)==physical['source_sha256'],'legacy conversion differs')
    table=pq.ParquetFile(source)
    offsets=[0]
    for i in range(table.num_row_groups):
        offsets.append(offsets[-1]+table.metadata.row_group(i).num_rows)
    items={v['corpus']:v for v in load(api)['corpora'] if v['corpus'] in candidates['corpora']}
    require(set(items)==set(candidates['corpora']),'missing release')
    result={}
    for name,item in items.items():
        url=item['url']
        version=item['version']
        require(url==f'https://object.pouta.csc.fi/OPUS-{name}/{version}/moses/da-en.txt.zip','unknown release')
        r=requests.get(url,timeout=60)
        r.raise_for_status()
        path=cache/(name+'.zip')
        path.write_bytes(r.content)
        with path.open('rb') as f:
            require(file_digest(f,'md5').hexdigest()==r.headers['ETag'].strip('"'),'bad download')
        with zipfile.ZipFile(path) as z:
            readme=z.read('README').decode()
            notice=z.read('LICENSE').decode() if 'LICENSE' in z.namelist() else None
        intervals=[(row[0],nxt[0]) for row,nxt in zip(physical['runs'],[*physical['runs'][1:],[physical['rows'],physical['end'],None]],strict=True) if row[2]==name]
        def converted():
            for lo,hi in intervals:
                for i,(a,b) in enumerate(zip(offsets[:-1],offsets[1:],strict=True)):
                    if lo<b and hi>a:
                        begin=max(a,lo)-a
                        length=min(b,hi)-max(a,lo)
                        yield from table.read_row_group(i,columns=['instruction','response']).slice(begin,length).to_pylist()
        rows=converted()
        same=0
        total=0
        blanks=0
        for da,en in read_pairs(path):
            total+=1
            if not da or not en:
                blanks+=1
                continue
            da_row,en_row=next(rows,None),next(rows,None)
            note='\n\nSource: OPUS '+name
            if da_row==dict(instruction='Translate this Danish text to English:\n\n'+da+note,response=en) and en_row==dict(instruction='Translate this English text to Danish:\n\n'+en+note,response=da):
                same+=1
        complete=next(rows,None) is None and 2*same==sum(b-a for a,b in intervals) and same+blanks==total
        result[name]=dict(release_url=url,release_sha256=sha(path),version=version,pairs=total,blank_pairs=blanks,
                          exact_direction_pairs=same,complete=complete,readme=readme,license_file=notice)
        print(name,complete,same,flush=True)
    (HERE/'opus-noncommercial-releases.json').write_bytes(orjson.dumps(dict(candidates_sha256=sha(screening),corpora=result),option=orjson.OPT_INDENT_2)+b'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
