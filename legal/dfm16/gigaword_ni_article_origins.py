"""Recover article and headline origins independently for NI Gigaword tasks."""
from collections import defaultdict, Counter
import gzip
import hashlib
from pathlib import Path
import sys
import zipfile

import orjson
from build import HERE, load, require, sha


def main(cache,archive):
    tasks=load(HERE/'gigaword-ni-definitions.json')
    require(sha(archive)==load(HERE/'flan-gigaword-scope.json')['upstream_archive']['sha256'],'archive identity mismatch')
    rows={}
    articles=defaultdict(list)
    for name,metadata in tasks.items():
        raw=(cache/('dfm16-'+name+'.json')).read_bytes()
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==metadata['blob'],'NI task changed')
        for instance in orjson.loads(raw)['Instances']:
            text=instance['input']
            if name.startswith('task289'):
                text,sep,title=text.removeprefix('Article: ').rpartition(' Title: ')
                require(bool(sep),'unexpected article-title format')
            else:
                title,=instance['output']
            key=instance['id']
            require(key not in rows,'duplicate NI ID')
            rows[key]=dict(task=name,article=[],pair=[])
            articles[text].append((key,title))
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            with z.open(f'org_data/{split}.src.txt') as src,z.open(f'org_data/{split}.tgt.txt') as tgt:
                for i,(a,b) in enumerate(zip(src,tgt,strict=True)):
                    a=a.decode().strip()
                    b=b.decode().strip()
                    if split!='test':
                        a=a.replace('<unk>','UNK')
                        b=b.replace('<unk>','UNK')
                    for key,title in articles.get(a,()):
                        rows[key]['article'].append([split,i])
                        if title==b:
                            rows[key]['pair'].append([split,i])
    counts=defaultdict(Counter)
    for row in rows.values():
        for field in ('article','pair'):
            if row[field]:
                counts[row['task']][field]+=1
    print(dict(counts))
    with gzip.open(HERE/'gigaword-ni-article-origins.json.gz','wb') as stream:
        stream.write(orjson.dumps(dict(archive_sha256=sha(archive),counts=counts,instances=rows)))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
