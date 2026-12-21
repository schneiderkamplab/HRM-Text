"""Reconcile the initial quality-filter decisions for original contact-bearing windows."""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import re
import argparse
from pathlib import Path

import orjson

from build import HERE, ROOT, load, require, sha


def main(source, destination):
    window_report = load(source)
    windows = {(r['doc'],r['chunk']):r for r in window_report['windows']}
    docs = {doc for doc,j in windows}
    evidence = load(HERE/'folketing-evidence.json')
    source_root = (ROOT/evidence['acquisition']).parent
    filt = load(ROOT/evidence['filter'])
    field = re.compile(rb'"source_row"\s*:\s*(\d+)')
    tasks = {}
    files = {}
    for family in filt['datasets']:
        for path in sorted((source_root/family/'data').glob('*.gz')):
            with gzip.open(path,'rb') as f:
                for i,line in enumerate(f):
                    row_id = field.search(line)
                    require(row_id is not None,'missing document number')
                    doc = int(row_id[1])
                    if doc not in docs:
                        continue
                    r = orjson.loads(line)
                    require(r['metadata']['source_row']==doc,'source reference mismatch')
                    j = int(r['source_id'].rsplit(':',1)[1])
                    if (doc,j) in windows:
                        ident = f'{family}/{path.name}:{i}'
                        require(ident not in tasks,'duplicate generated ID')
                        tasks[ident] = [doc,j,family]
            files[str(path.relative_to(ROOT))] = sha(path)
    expected = {(doc,j,task) for (doc,j),row in windows.items() for task in row['transforms']}
    require(set(map(tuple,tasks.values()))==expected,'generated transformations differ')
    decisions = defaultdict(list)
    suffixes = {k.encode() for k in tasks}
    field = re.compile(rb'"row_id"\s*:\s*"([^"]+)"')
    log_hashes = {}
    for path in map(lambda s:ROOT/s,filt['audit_files']):
        digest = sha256()
        with path.open('rb') as f:
            for line in f:
                digest.update(line)
                m = field.search(line)
                if m is None or m[1] not in suffixes:
                    continue
                r = orjson.loads(line)
                ident = r['row_id']
                decisions[ident].append([r['keep'],r['drop'],r['primary_failure_type']])
        log_hashes[str(path.relative_to(ROOT))] = digest.hexdigest()
    result = []
    counts = Counter()
    for ident,(doc,j,task) in tasks.items():
        votes = decisions[ident]
        keep = any(v[0] is True for v in votes)
        counts['kept' if keep else 'dropped']+=1
        counts['missing_decision']+=not votes
        result.append(dict(doc=doc,chunk=j,task=task,row_id=ident,votes=votes,kept=keep))
    out = dict(source_windows_sha256=sha(source),filter_sha256=sha(ROOT/evidence['filter']),shards=files,logs=log_hashes,counts=counts,rows=result)
    destination.write_bytes(orjson.dumps(out)+b'\n')
    print(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--windows',type=Path,default=HERE/'folketing-contact-windows.json')
    parser.add_argument('--output',type=Path,default=HERE/'folketing-contact-quality.json')
    args = parser.parse_args()
    main(args.windows,args.output)
