"""Repair pending 500K clone identifiers without modifying active claims."""
import json,sys,csv
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from eval_scheduler.store import SQLiteJobStore,_job,_definition,_validate_graph
from eval_scheduler.model import Job,Action as A
from eval_scheduler.progress_policy import normalize_jobs
from training_suspend.protocol import atomic_write
remote='/work/mimir/' in str(ROOT);out=ROOT/'logs/repairs'/('mimir-cross-sqrt-20261126' if remote else 'dfm-cross-sqrt-fullbp-20261126')
r=json.load(open(out/'preflight.json'));store=SQLiteJobStore(Path(r['database']));prefix=r['prefix']
with store._transaction() as db:old=list(map(_job,store._rows(db)))
revised=[];changes=[]
for j in old:
 if j.job_id.startswith(prefix+'-'):
  row=j.to_row();s=json.dumps(row);fixed=s.replace('step_5000000','step_500000');new=Job.from_row(json.loads(fixed))
  if _definition(new)!=_definition(j) or new.log_dir!=j.log_dir:changes.append((j,new))
  revised.append(new)
 else:revised.append(j)
gates=tuple(j.job_id for j in revised if j.job_id.startswith(prefix+'-step_500000-') and (j.action.value.startswith('eval_') or j.action in {A.WAIT_CHECKPOINT,A.EXPORT_HF}))
assert len(gates)>1000
for i,j in enumerate(revised):
 if j.job_id==prefix+'-step_550000-train':
  new=j.with_updates(deps=gates,deps_mode='terminal');changes.append((j,new));revised[i]=new
candidate=normalize_jobs(revised);_validate_graph(candidate)
byid={j.job_id:j for j in candidate};trains=sorted((j for j in candidate if j.job_id.startswith(prefix+'-') and j.action==A.TRAIN_UNTIL_STEP),key=lambda j:j.metadata['stop_after_step'])
assert len(trains)==23
for prev,j in zip(trains,trains[1:]):
 boundary=prev.job_id.removesuffix('-train')
 expected={x.job_id for x in candidate if x.job_id.startswith(boundary+'-') and (x.action.value.startswith('eval_') or x.action in {A.WAIT_CHECKPOINT,A.EXPORT_HF})}
 assert len(expected)>1000 and set(j.deps)==expected,(j.job_id,len(expected),len(j.deps))
assert all(a.status=='pending' and _definition(byid[b.job_id])==_definition(b) for a,b in changes)
with store._transaction(write=True) as db:
 claims=dict(db.execute('select job_id,token from jobs where token is not null'))
 for a,b in changes:
  rec=db.execute('select status,token,definition from jobs where job_id=?',(a.job_id,)).fetchone();assert rec[0]=='pending' and rec[1] is None and rec[2]==_definition(a)
 # SQLite does not enforce FK references here. Replace all incoming/outgoing names explicitly.
 mapping={a.job_id:b.job_id for a,b in changes if a.job_id!=b.job_id}
 for oldid,newid in mapping.items():
  db.execute('update dependencies set dependency=? where dependency=?',(newid,oldid))
  db.execute('update dependencies set job_id=? where job_id=?',(newid,oldid))
 for a,b in changes:
  db.execute('update jobs set job_id=?,definition=?,deps_mode=?,log_dir=? where job_id=?',(b.job_id,_definition(b),b.deps_mode,b.log_dir,a.job_id))
  db.execute('delete from dependencies where job_id=?',(b.job_id,));db.executemany('insert into dependencies values (?,?)',[(b.job_id,d) for d in b.deps])
 assert claims==dict(db.execute('select job_id,token from jobs where token is not null'))
atomic_write(out/'sequence-repair.json',dict(changed=len(changes),claims_preserved=claims,train_boundaries=len(trains),all_successive_gpu_gates_verified=True))
print('repaired',len(changes),'claims preserved',len(claims),flush=True)
