"""Reconcile individual aligned positions in DGT documents with residual differences."""
from contextlib import ExitStack
from pathlib import Path
import gzip
import hashlib
import sys
import zipfile

import numpy as np
import orjson

from build import HERE, load, require, sha
from opus_dgt_tmx import read_pairs
from opus_europarl_test_quarter import physical_ranges


def main(archive,cache):
    audit_file=HERE/'opus-dgt-attribution-all.json.gz'
    directory_file=HERE/'opus-dgt-volume-directories.json.gz'
    origins_file=HERE/'opus-document-origins.json.gz'
    audit,registry,origins=(orjson.loads(gzip.open(p).read()) for p in (audit_file,directory_file,origins_file))
    docs=origins['corpora']['DGT']
    require(sha(archive)==docs['release_sha256'] and audit['inputs'][directory_file.name]==sha(directory_file)
            and registry['origins_sha256']==sha(origins_file),'DGT inputs changed')
    src=load(HERE/'opus-source-summary.json')['sources']['DGT']
    statuses=np.zeros(src['acquired_pairs'],dtype=np.uint8)
    result={}
    catalogue=load(HERE/'opus-dgt-commission-distributions.json')['volumes']
    with ExitStack() as stack:
        z=stack.enter_context(zipfile.ZipFile(archive))
        da,en=(stack.enter_context(z.open('DGT.da-en.'+l)) for l in ('da','en'))
        pairs=iter(zip(da,en,strict=True))
        runs=docs['release_row_runs']
        for (start,doc),end in zip(runs,[r[0] for r in runs[1:]]+[len(statuses)],strict=True):
            if audit['documents'][str(doc)]['status']!='full_text_unverified':
                for _ in range(start,end):
                    next(pairs)
                continue
            (v,m),=registry['document_volume_members'][doc]
            volume=registry['volumes'][v]
            member,crc,size=volume['members'][m]
            with zipfile.ZipFile(cache/('-'.join(volume['url'].split('/')[-2:]))) as upstream:
                data=upstream.read(member)
                require(len(data)==size and upstream.getinfo(member).CRC==crc,'member differs')
            original=read_pairs(data)
            require(len(original)==end-start,'different number of bilingual units')
            meta,=catalogue[volume['url']]
            dated=bool(meta['modified'] and meta['license'] and meta['license']['id']=='COM_REUSE')
            differences=[]
            for pos,source in enumerate(original,start):
                target=tuple(s.decode().strip() for s in next(pairs))
                if all(a.split()==b.split() for a,b in zip(target,source,strict=True)):
                    statuses[pos]=1 if dated else 2
                else:
                    statuses[pos]=3
                    differences.append(dict(release_row=pos,source_row=pos-start,opus=target,tmx=source))
            result[str(doc)]=dict(volume=volume['url'],member=member,sha256=hashlib.sha256(data).hexdigest(),
                                   modified=meta['modified'],differences=differences)
        require(next(pairs,None) is None,'unmapped corpus')
    groups={}
    for code,label in [(1,'dated_text_match'),(2,'other_text_match'),(3,'text_differs')]:
        ranges=physical_ranges(statuses==code,src,HERE/'opus-physical-sources.json',HERE/'opus-acquisition-check.json','DGT')
        groups[label]=dict(rows=int(np.sum(statuses==code)),ranges=ranges,examples=sum(r[2]-r[1] for r in ranges),
                           tokens=sum(r[4]-r[3] for r in ranges))
    require(sum(v['tokens'] for v in groups.values())==audit['groups']['full_text_unverified']['tokens'],'scope differs')
    out=dict(attribution_sha256=sha(audit_file),documents=result,groups=groups)
    with (HERE/'opus-dgt-partial-documents.json.gz').open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print({k:(v['rows'],v['examples'],v['tokens']) for k,v in groups.items()})


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
