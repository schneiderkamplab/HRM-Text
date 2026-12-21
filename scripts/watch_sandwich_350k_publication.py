#!/usr/bin/env python3
"""Read-only 10-minute publication progress watcher; exits on full completion."""
import collections
import datetime
import fcntl
import json
import sqlite3
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'logs/scheduler/dfm11_architecture_comparison_20261110/sandwich-350k-publication-watch'
DB='/var/tmp/dfm11-architecture-comparison/jobs.sqlite'
PREFIX='sandwich-dfm11-step_350000-eval-%'
ACTIONS={'export_dfm_results','merge_standard','merge_euroeval','merge_dfm','merge_ifeval','average','report'}

def snapshot():
    with sqlite3.connect(f'file:{DB}?mode=ro',uri=True,timeout=15) as c:
        rows=c.execute("SELECT job_id,status,definition FROM jobs WHERE job_id LIKE ?",(PREFIX,)).fetchall()
    jobs=[(jid,status,json.loads(raw)) for jid,status,raw in rows]
    jobs=[(jid,status,d) for jid,status,d in jobs if d['action'] in ACTIONS]
    if not jobs:raise RuntimeError('No matching publication jobs')
    counts={a:dict(collections.Counter(s for _,s,d in jobs if d['action']==a)) for a in sorted(ACTIONS)}
    return dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),counts=counts,
                done=sum(s=='done' for _,s,_ in jobs),total=len(jobs),
                running=[jid for jid,s,_ in jobs if s=='running'],
                failed=[jid for jid,s,_ in jobs if s=='failed'],
                complete=all(s=='done' for _,s,_ in jobs))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'watcher.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        previous=None
        while True:
            try:
                row=snapshot()
                row['delta_done']=None if previous is None else row['done']-previous
                row['no_completion_in_interval']=previous is not None and row['done']==previous and not row['complete']
                previous=row['done']
            except Exception as e:
                row={'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'error':repr(e),'complete':False}
            with (OUT/'history.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
            tmp=OUT/'status.tmp';tmp.write_text(json.dumps(row,indent=2)+'\n');tmp.replace(OUT/'status.json')
            print(json.dumps(row),flush=True)
            if row['complete']:break
            time.sleep(600)

if __name__=='__main__':main()
