"""Verify retained message structures, including reasoning fields, against publisher rows."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson

from build import HERE, require, sha
from miromind_query_origins import read
from ultradata_query_sources import SNAPSHOT, REVISION, REPO


def fingerprint(messages):
    return hashlib.sha256(orjson.dumps(messages,option=orjson.OPT_SORT_KEYS)).digest()


def index_file(arg):
    path,meta,scratch = arg
    dest = scratch/(path+'.sha256')
    dest.parent.mkdir(parents=True,exist_ok=True)
    checksum = hashlib.sha256()
    n = 0
    with (SNAPSHOT/path).open('rb') as src, dest.open('wb') as out:
        for line in src:
            checksum.update(line)
            out.write(fingerprint(orjson.loads(line)['messages']))
            n += 1
    require(checksum.hexdigest()==meta['sha256'] and n==meta['rows'],'publisher source changed')


def reconcile(arg):
    shard,scratch = arg
    counts = Counter()
    mismatches = []
    checksum = hashlib.sha256()
    prev = None
    with Path(shard['source']).open('rb') as src:
        for i,line in enumerate(src):
            checksum.update(line)
            row = orjson.loads(line)
            p = row['provenance']
            require(p['repo_id']==REPO and p['revision']==REVISION,'retained reference changed')
            if p['file']!=prev:
                index = (scratch/(p['file']+'.sha256')).read_bytes()
                prev = p['file']
            offset = p['row']*32
            require(0<=offset<=len(index)-32,'invalid publisher ordinal')
            if fingerprint(row['messages'])==index[offset:offset+32]:
                counts['exact_messages'] += 1
            else:
                counts['different_messages'] += 1
                mismatches.append(i)
    require(checksum.hexdigest()==shard['sha256'] and sum(counts.values())==shard['rows'],'retained shard changed')
    return dict(directory=shard['directory'],counts=counts,mismatches=mismatches)


def main(scratch):
    source = 'ultradata-query-sources.json.gz'
    retained = read(source)
    scratch.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(index_file,((p,m,scratch) for p,m in retained['publisher_files'].items())))
        results = list(pool.map(reconcile,((s,scratch) for s in retained['shards'])))
    totals = Counter()
    for r in results:
        totals.update(r['counts'])
    require(sum(totals.values())==retained['retained_inputs'],'incomplete scan')
    dst = HERE/'ultradata-publisher-messages.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(source_sha256=sha(HERE/source),revision=REVISION,counts=totals,shards=results)))
    tmp.replace(dst)
    print(totals)


if __name__=='__main__':
    main(Path(sys.argv[1]))
