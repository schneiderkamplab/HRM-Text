"""Reconcile DGT and EUbookshop publication identifiers with both physical conversions."""
from collections import Counter
import gzip
from pathlib import Path
import sys
import zipfile

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA,HERE,load,require,sha


def main(cache):
    summary_file=HERE/'opus-source-summary.json'
    physical_file=HERE/'opus-physical-sources.json'
    acquisition_file=HERE/'opus-acquisition-check.json'
    summary,physical,acquired=map(load,(summary_file,physical_file,acquisition_file))
    names=('DGT','EUbookshop')
    selected={k:summary['sources'][k] for k in names}
    raw=DATA/'downloads/datasets/opus/opus_da_en.jsonl.gz'
    require(sha(raw)==acquired['raw_sha256'],'acquisition mismatch')
    mapping=np.full(acquired['raw_pairs'],-1,dtype=np.int32)
    for name in names:
        mapping_data=selected[name]
        require(mapping_data['complete'],'unverified release')
    counters=Counter()
    for i,line in enumerate(gzip.open(raw)):
        if b'DGT' in line or b'EUbookshop' in line:
            row=orjson.loads(line)
            name=row['source']
            if name in names:
                mapping[i]=counters[name]
                counters[name]+=1
    results={}
    skips=np.array(acquired['skipped_raw_rows'],dtype=np.int64)
    skip_positions=skips-np.arange(len(skips))
    for name,info in selected.items():
        path=cache/(name+'-'+info['candidate_version']+'.zip')
        require(sha(path)==info['archive_sha256'],'release mismatch')
        docids={}
        runs=[]
        with zipfile.ZipFile(path) as z:
            member,=[n for n in z.namelist() if n.endswith('.ids')]
            with z.open(member) as f:
                for i,line in enumerate(f):
                    da,en,da_segments,en_segments=line.decode().rstrip('\r\n').split('\t')
                    require(da and en and da_segments and en_segments,'missing publication or segment')
                    doc=docids.setdefault((da,en),len(docids))
                    if not runs or runs[-1][1]!=doc:
                        runs.append((i,doc))
        require(i+1==counters[name]==info['acquired_pairs'],'document index length differs')
        starts,docs=np.asarray(runs,dtype=np.int64).T
        report={}
        for family in ('opus','opus_da_en_repaired'):
            num=np.zeros(len(docids),dtype=np.int64)
            tokens=np.zeros_like(num)
            for loc,record in physical['locators'].items():
                group,filename=loc.split('__',1)
                if group!=family:
                    continue
                root=DATA/'tokenized_dfm11'/loc
                inst,resp=(np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_len','resp_len'))
                if family!='opus':
                    raw_rows=pq.read_table(DATA/'converted_sources'/family/filename,columns=['source_row']).column(0).to_numpy()
                for run,nxt in zip(record['runs'],[*record['runs'][1:],[record['rows'],record['end'],None]],strict=True):
                    if run[2]!=name:
                        continue
                    for a in range(run[0],nxt[0],200000):
                        b=min(nxt[0],a+200000)
                        if family=='opus':
                            pairs=np.arange(a,b,dtype=np.int64)//2
                            coords=pairs+np.searchsorted(skip_positions,pairs,side='right')
                        else:
                            coords=raw_rows[a:b]
                        ordinals=mapping[coords]
                        require(np.all(ordinals>=0) and np.all(ordinals<counters[name]),'unmapped acquisition row')
                        subjects=docs[np.searchsorted(starts,ordinals,side='right')-1]
                        np.add.at(num,subjects,1)
                        np.add.at(tokens,subjects,inst[a:b]+resp[a:b])
            report[family]=dict(rows=num.tolist(),tokens=tokens.tolist())
        require(sum(sum(v['tokens']) for v in report.values())==info['tokens'] and
                sum(sum(v['rows']) for v in report.values())==info['rows'],'physical attribution counts differ')
        results[name]=dict(member=member,source_pairs=list(docids),release_row_runs=runs,physical_by_document=report,
                           release_sha256=info['archive_sha256'])
        print(name,len(docids),len(runs),info['tokens'],flush=True)
    receipt=dict(source_summary_sha256=sha(summary_file),physical_sha256=sha(physical_file),acquisition_sha256=sha(acquisition_file),corpora=results)
    with (HERE/'opus-document-origins.json.gz').open('wb') as raw_out:
        with gzip.GzipFile(filename='',fileobj=raw_out,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(receipt))


if __name__=='__main__':
    main(Path(sys.argv[1]))
