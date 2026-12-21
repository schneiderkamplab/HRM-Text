"""Join retained UltraData queries to exact publisher rows and their upstream labels."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from pathlib import Path

import orjson

from build import DATA, HERE, load, require, sha


REPO = 'openbmb/UltraData-SFT-2605'
SNAPSHOT = DATA/'dfm16/expansion-v1/downloads/openbmb__UltraData-SFT-2605/snapshot'
REVISION = 'affda6aca75e7cff78e73f93ad08d4c3b01f097c'


def query_digest(row):
    queries = [m['content'] for m in row['messages'] if m['role']=='user']
    require(bool(queries), 'missing user query')
    return hashlib.sha256(orjson.dumps(queries)).hexdigest()


def index_file(args):
    relative, scratch = args
    path = SNAPSHOT/relative
    cache = scratch/(relative+'.gz')
    cache.parent.mkdir(parents=True,exist_ok=True)
    metadata = SNAPSHOT/'.cache/huggingface/download'/(relative+'.metadata')
    rev, oid = metadata.read_text().splitlines()[:2]
    require(rev==REVISION and len(oid)==64,'publisher revision or LFS metadata mismatch')
    digest = hashlib.sha256()
    count = 0
    with path.open('rb') as raw, gzip.open(cache,'wb',compresslevel=1) as out:
        for line in raw:
            digest.update(line)
            row = orjson.loads(line)
            require(isinstance(row['source'],str) and row['source'],'missing upstream label')
            out.write(orjson.dumps([query_digest(row),row['source']])+b'\n')
            count += 1
    require(digest.hexdigest()==oid,'publisher file content mismatch')
    return relative,dict(sha256=oid,rows=count)


def join_shard(args):
    shard, scratch = args
    source = Path(shard['source'])
    digest = hashlib.sha256()
    cached_file = None
    labels = Counter()
    runs = []
    unresolved = Counter()
    with source.open('rb') as raw:
        for pos,line in enumerate(raw):
            digest.update(line)
            row = orjson.loads(line)
            provenance = row['provenance']
            require(provenance['repo_id']==REPO and provenance['revision']==REVISION,'retained provenance mismatch')
            relative = provenance['file']
            if relative!=cached_file:
                with gzip.open(scratch/(relative+'.gz'),'rb') as index:
                    indexed = [orjson.loads(record) for record in index]
                cached_file = relative
            index = provenance['row']
            require(0<=index<len(indexed),'publisher row outside file')
            expected,label = indexed[index]
            if query_digest(row)!=expected:
                unresolved[relative] += 1
                label = None
            if label is not None:
                labels[label] += 1
            if not runs or runs[-1][1]!=label:
                runs.append([pos,label])
    require(digest.hexdigest()==shard['sha256'] and sum(labels.values())+sum(unresolved.values())==shard['source_rows'],
            'retained shard identity or row count mismatch')
    return dict(directory=shard['directory'],source=shard['source'],sha256=shard['sha256'],rows=shard['source_rows'],
                upstream_counts=labels,unmatched_by_file=unresolved,source_label_runs=runs)


def main(scratch, workers):
    registry = HERE/'reservoir-lineage.json'
    shards = load(registry)['sources'][REPO]['shards']
    files = sorted({f for s in shards for f in s['source_files']})
    scratch.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        originals = dict(pool.map(index_file,((f,scratch) for f in files)))
        matches = list(pool.map(join_shard,((s,scratch) for s in shards)))
    totals = Counter()
    for shard in matches:
        totals.update(shard['upstream_counts'])
    result = dict(revision=REVISION,reservoir_sha256=sha(registry),publisher_files=originals,
                  retained_inputs=sum(s['rows'] for s in matches),matched_inputs=sum(totals.values()),
                  upstream_counts=totals,shards=matches)
    path = HERE/'ultradata-query-sources.json.gz'
    temporary = path.with_suffix('.partial')
    with gzip.open(temporary,'wb') as out:
        out.write(orjson.dumps(result,option=orjson.OPT_SORT_KEYS))
    temporary.replace(path)
    print(result['retained_inputs'],result['matched_inputs'],len(totals))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scratch',type=Path)
    parser.add_argument('--workers',type=int,default=8)
    args = parser.parse_args()
    main(args.scratch,args.workers)
