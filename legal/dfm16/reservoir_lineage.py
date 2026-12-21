"""Recover the source identities of every original reservoir shard, including omitted rows."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path

import numpy as np
import orjson
from build import BACK, DATA, label, load, require, sha


def audit(part):
    original = Path(part['original_path'])
    novel = Path(part['path'])
    require((original/'tokens.npy').samefile(novel/'tokens.npy'), 'reservoir payload mismatch')
    token_root = next(p for p in original.parents if p.name=='tokenized')
    source = token_root.parent/'input'/original.relative_to(token_root)
    counts, files = Counter(), Counter()
    digest = hashlib.sha256()
    with source.open('rb') as f:
        for line in f:
            digest.update(line)
            row = orjson.loads(line)
            provenance = row['provenance']
            repo = provenance.get('repo_id') or provenance['repo']
            version = provenance.get('revision') or provenance.get('archive_sha256')
            require(repo and version and row['id'], 'missing source or row identity')
            counts[repo,version] += 1
            files[provenance.get('file') or provenance.get('url') or 'unresolved'] += 1
    n = len(np.load(original/'inst_start.npy',mmap_mode='r'))
    require(len(counts)==1 or n==0, f'cannot assign a single acquisition at {source}')
    return dict(directory=label(novel),original=label(original),source=label(source),rows=n,source_rows=sum(counts.values()),
                sha256=digest.hexdigest(),identities=[dict(repo=k,revision=v,rows=c) for (k,v),c in sorted(counts.items())],
                source_files=dict(sorted(files.items())))


if __name__=='__main__':
    folder = DATA/'dfm16/open-work-v1-20261130/prepared-overlap/novel'
    report = {}
    with ProcessPoolExecutor(12) as pool:
        for receipt in sorted(folder.glob('*/prepared.json')):
            p = load(receipt)
            shards = list(pool.map(audit,p['parts']))
            copied = {str(q.parent) for q in Path(p['tokenized_path']).rglob('inst_len.npy')}
            require(copied=={part['path'] for part in p['parts']} and len(copied)==len(shards),
                    'physical shard coverage mismatch')
            report[p['repo_id']] = dict(shards=shards, prepared=label(receipt), sha256=sha(receipt))
    print(json.dumps(dict(validated_sha256=sha(BACK/'validated.json'),sources=report),sort_keys=True,indent=2))
