"""Audit native first-turn overlap against every published SWE-rebench leaderboard split."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from terminal_swe_native import scan


def main(directory,repair=False):
    manifest=load(directory/'manifest.json')
    texts=defaultdict(list)
    ids=set()
    for spec in manifest:
        p=directory/spec['name']
        require(sha(p)==spec['sha256'],'leaderboard download digest mismatch')
        for r in pq.read_table(p,columns=['instance_id','problem_statement']).to_pylist():
            text=' '.join(r['problem_statement'].split())
            require(bool(text),'missing leaderboard statement')
            ids.add(r['instance_id'].casefold())
            texts[text].append((p.name,r['instance_id']))
    with gzip.open(HERE/'terminal-swe-tasks.jsonl.gz') as f:
        tasks={r['task'].casefold() for r in map(orjson.loads,f)}
    counts,scanned,out=scan(texts,'terminal-swe-leaderboard'+('-repair' if repair else ''),lambda _:True,repair)
    with gzip.open(out) as f:
        matched={task for r in map(orjson.loads,f) for _,task in r['sources']}
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],publisher_files=manifest,
                          unique_ids=len(ids),unique_statements=len(texts),shortest_statement=min(map(len,texts)),
                          direct_task_id_overlap=sorted(ids&tasks),matched_statement_ids=sorted(matched),
                          scanned=scanned,counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2:]==['--repair'])
