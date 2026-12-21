"""Resolve OPUS document stems against public JRC DGT-TM volume directories."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
from pathlib import PurePosixPath
import re
import zipfile

import orjson
import requests

from build import HERE, require, sha


def directory(url):
    for size in (262144,1048576,4194304):
        r=requests.get(url,headers={'Range':f'bytes=-{size}'},timeout=30,stream=True)
        with r:
            require(r.status_code==206 and 'Content-Range' in r.headers,'server did not return byte range')
            body=r.content
            try:
                z=zipfile.ZipFile(io.BytesIO(body))
            except zipfile.BadZipFile:
                continue
            with z:
                entries=[(v.filename,v.CRC,v.file_size) for v in z.infolist() if v.filename.lower().endswith('.tmx')]
            return dict(url=url,range=r.headers['Content-Range'],tail_sha256=hashlib.sha256(body).hexdigest(),
                        members=entries)
    raise ValueError(url+' ZIP directory too large')


def main():
    url='https://joint-research-centre.ec.europa.eu/language-technology-resources/dgt-translation-memory_en'
    page=requests.get(url,timeout=30)
    page.raise_for_status()
    urls=sorted(set(re.findall(r'https://wt-public.emm4u.eu/Resources/DGT-TM-[^"<> ]+?\.zip',page.text)))
    require(urls,'no volume links')
    with ThreadPoolExecutor(max_workers=5) as pool:
        volumes=list(pool.map(directory,urls))
    index=defaultdict(list)
    for volume,v in enumerate(volumes):
        for member,(name,crc,size) in enumerate(v['members']):
            stem=PurePosixPath(name).stem
            index[re.sub(r'[^A-Za-z0-9_-]','_',stem)].append([volume,member])
    origins=HERE/'opus-document-origins.json.gz'
    docs=orjson.loads(gzip.open(origins).read())['corpora']['DGT']
    assignments=[]
    counts=defaultdict(Counter)
    for i,(da,en) in enumerate(docs['source_pairs']):
        stem=da.removeprefix('da/').removesuffix('.xml.gz')
        require(en=='en/'+stem+'.xml.gz','document stems differ')
        hits=index.get(stem,[])
        bucket='unique' if len(hits)==1 else 'multiple' if hits else 'unmatched'
        weights=sum(r['tokens'][i] for r in docs['physical_by_document'].values())
        counts[bucket].update(documents=1,tokens=weights)
        assignments.append(hits)
    out=dict(page=url,page_sha256=hashlib.sha256(page.content).hexdigest(),origins_sha256=sha(origins),
             volumes=volumes,document_volume_members=assignments,counts=counts)
    with (HERE/'opus-dgt-volume-directories.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(len(volumes),dict(counts))


if __name__=='__main__':
    main()
