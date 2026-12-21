"""Find complete WikiHop support passages in pinned title-bearing source editions."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha


def key(text):
    return hashlib.sha256(' '.join(text.split()).encode()).digest()


def wiki_file(path):
    metadata = path.parent/'.cache/huggingface/download'/(path.name+'.metadata')
    rev,oid = metadata.read_text().splitlines()[:2]
    require(len(rev)==40 and sha(path)==oid,'Wikimedia reference digest mismatch')
    matches = {}
    n = 0
    with gzip.open(path,'rb') as stream:
        for i,line in enumerate(stream):
            n += 1
            r = orjson.loads(line)
            meta = r['metadata']
            if meta.get('namespace')!='0' or meta.get('wiki') not in ('wikipedia.com','en.wikipedia.org'):
                continue
            for para in r['text'].split('\n'):
                if not para.strip():
                    continue
                q = key(para)
                if q in supports:
                    matches.setdefault((q,meta['title']),[i,r['id'],meta['url'],meta['license']])
    return dict(path=path.name,revision=rev,sha256=oid,rows=n),matches


def main():
    source = HERE/'wikihop-source.json'
    db = HERE/'dbpedia14-source.json'
    global supports
    supports = Counter()
    for m in load(source)['shards']:
        split = m['path'].split('/')[1]
        p = Path('/var/tmp/dfm16-wikihop')/(split+'.parquet')
        require(sha(p)==m['sha256'],'WikiHop source changed')
        if split=='train':
            for batch in pq.ParquetFile(p).iter_batches(columns=['supports'],batch_size=1024):
                for passages in batch.column(0).to_pylist():
                    supports.update(key(t) for t in passages if t.strip())
    refs = defaultdict(list)
    files = []
    for m in load(db)['shards']:
        p = Path('/var/tmp/dfm16-dbpedia14')/Path(m['url']).name
        require(sha(p)==m['sha256'],'DBpedia source changed')
        i = 0
        for batch in pq.ParquetFile(p).iter_batches(columns=['title','content'],batch_size=1024):
            for title,abstract in zip(*(v.to_pylist() for v in batch.columns),strict=True):
                q = key(abstract)
                if q in supports:
                    refs[q].append([len(files),i,title])
                i += 1
        require(i==m['rows'],'DBpedia rows changed')
        files.append(dict(**m,source='DBpedia 14'))
    def save(name):
        dst = HERE/name
        tmp = dst.with_suffix('.partial')
        with gzip.open(tmp,'wb') as stream:
            stream.write(orjson.dumps(dict(wikihop_sha256=sha(source),dbpedia_sha256=sha(db),files=files,
                 normalization='collapse whitespace and strip ends; preserve case and punctuation',
                 train_support_occurrences=sum(supports.values()),distinct_supports=len(supports),
                 matched_occurrences=sum(supports[q] for q in refs),matches={q.hex():v for q,v in refs.items()})))
        tmp.replace(dst)
        print(name,len(refs),sum(supports[q] for q in refs),flush=True)
    save('wikihop-dbpedia-passages.json.gz')
    paths = sorted((DATA/'downloads/datasets/common_pile_wikimedia_filtered').glob('*.json.gz'))
    require(paths,'missing Wikimedia files')
    with ProcessPoolExecutor(4) as pool:
        for meta,hits in pool.map(wiki_file,paths):
            for (q,title),r in hits.items():
                refs[q].append([len(files),r[0],title,*r[1:]])
            files.append(dict(**meta,source='Wikimedia filtered'))
    save('wikihop-titled-passages.json.gz')


if __name__=='__main__':
    main()
