"""Map Europarl's publisher-designated evaluation quarter to both native conversions."""
from collections import Counter
import gzip
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def main(archive):
    physical = HERE/'opus-physical-sources.json'
    acquisition = HERE/'opus-acquisition-check.json'
    summary = HERE/'opus-source-summary.json'
    src = load(summary)['sources']['Europarl']
    require(src['complete'] and sha(archive)==src['archive_sha256'],'release mismatch')
    selected = np.zeros(src['acquired_pairs'],dtype=bool)
    cursor = 0
    docs = Counter()
    with zipfile.ZipFile(archive) as z,z.open('Europarl.da-en.xml') as f:
        for line in f:
            if line.startswith(b'<linkGrp '):
                da,en = re.search(rb'fromDoc="da/([^"]+)" toDoc="en/([^"]+)"',line).groups()
                require(da==en,'document dates differ')
                match = re.match(rb'ep-(\d{2})-(\d{2})-(\d{2})(?:\.|-)',da)
                require(match,'missing date')
                in_quarter = match[1]==b'00' and match[2] in (b'10',b'11',b'12')
            elif line.startswith(b'<link '):
                require(re.search(rb'xtargets="[0-9 ]+;[0-9 ]+"',line),'unpaired XML link')
                selected[cursor]=in_quarter
                if in_quarter:
                    docs[da.decode()]+=1
                cursor+=1
    require(cursor==len(selected),'release count differs')
    ranges=physical_ranges(selected,src,physical,acquisition)
    out=dict(archive_sha256=src['archive_sha256'],inputs={p.name:sha(p) for p in (summary,physical,acquisition)},
             publisher='https://www.statmt.org/europarl/',section='Test Sets',documents=docs,release_pairs=int(selected.sum()),
             ranges=ranges,examples=sum(r[2]-r[1] for r in ranges),tokens=sum(r[4]-r[3] for r in ranges))
    with (HERE/'opus-europarl-test-quarter.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(len(docs),out['release_pairs'],len(ranges),out['examples'],out['tokens'])


def physical_ranges(selected,src,physical,acquisition,source_name='Europarl'):
    locs=load(physical)['locators']
    legacy=locs['opus__opus_da_en.parquet']
    first,=[r[0]//2 for r in legacy['runs'] if r[2]==source_name]
    skips=np.array(load(acquisition)['skipped_raw_rows'])
    skipped_positions=skips-np.arange(len(skips))
    raw_first=int(first+np.searchsorted(skipped_positions,first,side='right'))
    omitted=np.count_nonzero((skips>=raw_first)&(skips<raw_first+len(selected)))
    require(legacy['rows_by_corpus'][source_name]==2*(len(selected)-omitted),'noncontiguous source')
    ranges=[]
    nrows=tokens=0
    for loc,record in locs.items():
        family,filename=loc.split('__',1)
        for run,nxt in zip(record['runs'],[*record['runs'][1:],[record['rows'],record['end'],None]],strict=True):
            a,offset,corpus=run
            if corpus!=source_name:
                continue
            b=nxt[0]
            root=DATA/'tokenized_dfm11'/loc
            inst,resp=(np.load(root/(key+'.npy'),mmap_mode='r') for key in ('inst_len','resp_len'))
            if family=='opus':
                pairs=np.arange(a,b)//2
                coords=pairs+np.searchsorted(skipped_positions,pairs,side='right')-raw_first
            else:
                coords=pq.read_table(DATA/'converted_sources'/family/filename,columns=['source_row']).column(0).slice(a,b-a).to_numpy()-raw_first
            require(np.all((coords>=0)&(coords<len(selected))),'acquisition row outside release')
            edges=np.r_[offset,offset+np.cumsum(inst[a:b]+resp[a:b],dtype=np.int64)]
            require(edges[-1]==nxt[1],'token edge differs')
            bounds=np.flatnonzero(np.diff(np.r_[False,selected[coords],False]))
            for left,right in bounds.reshape(-1,2):
                ranges.append([loc,int(a+left),int(a+right),int(edges[left]),int(edges[right])])
            nrows+=b-a
            tokens+=nxt[1]-offset
    require((nrows,tokens)==(src['rows'],src['tokens']),'physical scope differs')
    ranges.sort(key=lambda r:r[-2])
    require(all(a[-1]<=b[-2] for a,b in zip(ranges,ranges[1:])),'overlapping intervals')
    return ranges


if __name__=='__main__':
    main(Path(sys.argv[1]))
