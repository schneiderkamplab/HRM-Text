"""Verify where each title-linked WikiHop support appears within the referenced article."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import sqlite3
import sys
import unicodedata

import orjson
import pyarrow.parquet as pq

from build import DATA,HERE,require,sha
from miromind_query_origins import read
from wikihop_passage_titles import key


def scan(arg):
    f,meta,wanted = arg
    hits = []
    def verify(i,title,paragraphs,strip_heading=False):
        paragraphs = [t for t in paragraphs if t.strip()]
        heading = None
        if strip_heading and paragraphs and unicodedata.normalize('NFC',paragraphs[0].strip())==unicodedata.normalize('NFC',title.strip()):
            heading = key(paragraphs.pop(0)).hex()
        for h,expected in wanted[i]:
            require(title==expected,'recorded title mismatch')
            positions = [pos for pos,t in enumerate(paragraphs) if key(t).hex()==h]
            if h==heading:
                positions.insert(0,-1)
            require(positions,'recorded paragraph missing')
            hits.append([h,f,i,title,positions])
    edition = meta['source']
    if edition=='DBpedia 14':
        path = Path('/var/tmp/dfm16-dbpedia14')/Path(meta['url']).name
        require(sha(path)==meta['sha256'],'DBpedia file changed')
        i = 0
        for batch in pq.ParquetFile(path).iter_batches(columns=['title','content']):
            for title,abstract in zip(*(col.to_pylist() for col in batch.columns),strict=True):
                if i in wanted:
                    verify(i,title,[abstract])
                i += 1
    elif edition=='Wikimedia filtered':
        path = DATA/'downloads/datasets/common_pile_wikimedia_filtered'/meta['path']
        require(sha(path)==meta['sha256'],'Wikimedia file changed')
        with gzip.open(path,'rb') as stream:
            for i,line in enumerate(stream):
                if i not in wanted:
                    continue
                row = orjson.loads(line)
                title = row['metadata']['title']
                verify(i,title,row['text'].splitlines(),strip_heading=True)
    elif edition=='DrQA Wikipedia 2016-12-21':
        path = Path('/var/tmp/dfm16-drqa/docs.db')
        require(sha(path)==meta['sqlite_sha256'],'DrQA file changed')
        with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
            for i in wanted:
                title,body = db.execute('SELECT id,text FROM documents WHERE rowid=?',(i,)).fetchone()
                verify(i,title,body.splitlines(),strip_heading=True)
    else:
        raise ValueError(edition)
    return hits


def main(catalogue):
    d = read(catalogue)
    by_file = defaultdict(lambda:defaultdict(list))
    for h,refs in d['matches'].items():
        for f,i,title,*_ in refs:
            by_file[f][i].append([h,title])
    rows = defaultdict(list)
    with ProcessPoolExecutor(4) as pool:
        for hits in pool.map(scan,[(f,d['files'][f],dict(w)) for f,w in by_file.items()]):
            for h,f,i,title,positions in hits:
                rows[h].append([f,i,title,positions])
    require(all(len(rows[h])==len(refs) for h,refs in d['matches'].items()),'incomplete title position review')
    counts = Counter()
    for refs in rows.values():
        leads = {unicodedata.normalize('NFC',title) for _,_,title,pos in refs if 0 in pos}
        counts['multiple_opening_titles' if len(leads)>1 else 'single_opening_title' if leads else 'no_opening_title'] += 1
    dst = HERE/catalogue.replace('passages.json.gz','title-positions.json.gz')
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(catalogue_sha256=sha(HERE/catalogue),counts=counts,matches=rows)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(sys.argv[1])
