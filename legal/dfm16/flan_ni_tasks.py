"""Reconcile DFM16 FLAN NIv2 filenames with the upstream task tree and official splits."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

import requests

from build import HERE, load, require, sha

REVISION='55a365637381ce7f3748fa2eac7aef1a113bbb82'
RAW=f'https://raw.githubusercontent.com/allenai/natural-instructions/{REVISION}/'


def main(tree):
    listing=load(tree)
    require(not listing['truncated'] and listing['sha']==REVISION,'unexpected upstream tree')
    blobs={r['path']:r['sha'] for r in listing['tree'] if r['type']=='blob'}
    labels=defaultdict(dict)
    for scheme in ('default','xlingual'):
        for split in ('train','test','excluded'):
            path=f'splits/{scheme}/{split}_tasks.txt'
            response=requests.get(RAW+path,timeout=30)
            response.raise_for_status()
            raw=response.content
            require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[path],
                    'upstream split hash mismatch')
            for task in raw.decode().splitlines():
                task=task.strip()
                if task:
                    require(scheme not in labels[task],'ambiguous task split')
                    labels[task][scheme]=split
    tasks=defaultdict(Counter)
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'flan__niv2' in line:
                r=json.loads(line)
                name=Path(r['locator']).name
                if name.startswith('flan__niv2'):
                    family,variant,task=name.split('__',2)
                    prefix=family+'__'+variant
                    tasks[task.removesuffix('.parquet')][prefix]+=r['end']-r['start']
    rows=[]
    for task,variants in sorted(tasks.items()):
        path=f'tasks/{task}.json'
        rows.append(dict(task=task,blob=blobs.get(path),splits=labels.get(task,{}),tokens_by_variant=variants))
    totals={}
    for scheme in ('default','xlingual'):
        token_counts=Counter()
        task_counts=Counter()
        for row in rows:
            split=row['splits'].get(scheme,'unlisted')
            token_counts[split]+=sum(row['tokens_by_variant'].values())
            task_counts[split]+=1
        totals[scheme]=dict(tasks=task_counts,tokens=token_counts)
    print(json.dumps(dict(revision=REVISION,tree_sha256=sha(tree),backing=load(HERE/'backing.json')['digest'],
                          distinct_tasks=len(rows),with_task_blob=sum(bool(r['blob']) for r in rows),
                          splits=totals,rows=rows),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tree',type=Path)
    main(parser.parse_args().tree)
