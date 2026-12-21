"""Compare retained bilingual rows with paired translation units in official TMX volumes."""
import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import orjson

from build import HERE, require, sha


def read_pairs(content):
    result=[]
    root=ET.fromstring(content)
    for unit in root.iter('tu'):
        pair={}
        for variant in unit.findall('tuv'):
            lang=(variant.get('lang') or variant.get('{http://www.w3.org/XML/1998/namespace}lang','')).lower().split('-')[0]
            seg=variant.find('seg')
            if lang in ('da','en') and seg is not None:
                pair[lang]=''.join(seg.itertext()).strip()
        if pair.get('da') and pair.get('en'):
            result.append((pair['da'],pair['en']))
    return result


def main(archive,cache,ambiguous,whitespace=False):
    directory=HERE/'opus-dgt-volume-directories.json.gz'
    origins=HERE/'opus-document-origins.json.gz'
    registry=orjson.loads(gzip.open(directory).read())
    docs=orjson.loads(gzip.open(origins).read())['corpora']['DGT']
    require(sha(origins)==registry['origins_sha256'] and sha(archive)==docs['release_sha256'],'source mismatch')
    runs=docs['release_row_runs']
    require(len(runs)==len(docs['source_pairs'])==len({doc for _,doc in runs}),'noncontiguous documents')
    report={}
    with ExitStack() as stack:
        volumes={}
        z=stack.enter_context(zipfile.ZipFile(archive))
        da,en=(stack.enter_context(z.open('DGT.da-en.'+l)) for l in ('da','en'))
        pairs=iter(zip(da,en,strict=True))
        for (lo,doc),end in zip(runs,[r[0] for r in runs[1:]]+[3244595],strict=True):
            candidates=registry['document_volume_members'][doc]
            inspect=not ambiguous or len(candidates)>1
            rows=[]
            for _ in range(lo,end):
                a,b=next(pairs)
                if inspect:
                    rows.append((a.decode().strip(),b.decode().strip()))
            if not inspect:
                continue
            if whitespace:
                rows=[tuple(' '.join(t.split()) for t in pair) for pair in rows]
            hits=[]
            for i,j in candidates:
                volume=registry['volumes'][i]
                if i not in volumes:
                    p=cache/('-'.join(volume['url'].split('/')[-2:]))
                    volumes[i]=stack.enter_context(zipfile.ZipFile(p))
                name,crc,size=volume['members'][j]
                info=volumes[i].getinfo(name)
                require((info.CRC,info.file_size)==(crc,size),'member identity differs')
                raw=volumes[i].read(info)
                record=dict(volume=i,member=j,sha256=hashlib.sha256(raw).hexdigest())
                try:
                    upstream=read_pairs(raw)
                    if whitespace:
                        upstream=[tuple(' '.join(t.split()) for t in pair) for pair in upstream]
                    record.update(upstream_pairs=len(upstream),same_order=rows==upstream,
                                  matched_with_multiplicity=sum((Counter(rows)&Counter(upstream)).values()))
                except ET.ParseError as exc:
                    record['xml_error']=str(exc)
                hits.append(record)
            report[str(doc)]=dict(rows=len(rows),candidates=hits)
        require(next(pairs,None) is None,'unmapped release rows')
    out=dict(directory_sha256=sha(directory),opus_sha256=sha(archive),documents=report)
    tag='ambiguous' if ambiguous else 'all'
    if whitespace:
        tag+='-whitespace'
        out['comparison']='collapse Unicode whitespace independently in both aligned languages'
    path=HERE/('opus-dgt-tmx-'+tag+'.json.gz')
    with path.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        g.write(orjson.dumps(out))
    print(len(report),Counter(sum(c.get('same_order',False) for c in r['candidates']) for r in report.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('cache',type=Path)
    p.add_argument('--ambiguous',action='store_true')
    p.add_argument('--whitespace',action='store_true')
    a=p.parse_args()
    main(a.archive,a.cache,a.ambiguous,a.whitespace)
