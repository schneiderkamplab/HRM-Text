"""Find WikiHop support passages in DrQA's December 2016 English Wikipedia edition."""
from collections import Counter
import gzip
from pathlib import Path
import sqlite3

import orjson
import pyarrow.parquet as pq

from build import HERE,load,require,sha
from miromind_query_origins import read
from wikihop_passage_titles import key


def main():
    root = Path('/var/tmp/dfm16-drqa')
    source = load(root/'source.json')
    require(source['url']=='https://dl.fbaipublicfiles.com/drqa/docs.db.gz' and
            source['multipart_etag']=='04f6c0efcee71e0f5fff4e5fb563969f-542' and
            sha(root/'docs.db')==source['sqlite_sha256'],'DrQA edition changed')
    supports = Counter()
    meta, = [s for s in load(HERE/'wikihop-source.json')['shards'] if '/train/' in s['path']]
    wiki = Path('/var/tmp/dfm16-wikihop/train.parquet')
    require(sha(wiki)==meta['sha256'],'training archive changed')
    for batch in pq.ParquetFile(wiki).iter_batches(columns=['supports'],batch_size=1024):
        for passages in batch.column(0).to_pylist():
            supports.update(key(t).hex() for t in passages if t.strip())
    parent = 'wikihop-titled-passages.json.gz'
    d = read(parent)
    require(len(supports)==d['distinct_supports'],'support count changed')
    matches = d['matches']
    file_index = len(d['files'])
    n = 0
    with sqlite3.connect((root/'docs.db').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        for i,title,body in db.execute('SELECT rowid, id, text FROM documents'):
            n += 1
            for para in set(body.splitlines()):
                if para.strip():
                    h = key(para).hex()
                    if h in supports:
                        matches.setdefault(h,[]).append([file_index,i,title])
    require(n==5075182,'incomplete DrQA database')
    d['files'].append(dict(**source,source='DrQA Wikipedia 2016-12-21',rows=n))
    d['parent_sha256'] = sha(HERE/parent)
    d['matched_occurrences'] = sum(supports[h] for h in matches)
    dst = HERE/'wikihop-drqa-passages.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(d))
    tmp.replace(dst)
    print(n,len(matches),d['matched_occurrences'])


if __name__=='__main__':
    main()
