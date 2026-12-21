"""Keep the explicitly stopped full-BP run stopped if concat qualification fails."""
import json,time
from pathlib import Path
from eval_scheduler.store import SQLiteJobStore,_definition
from eval_scheduler.model import Action,JobStatus
from eval_scheduler.progress_policy import normalize_jobs
from training_suspend.protocol import atomic_write

def publish(output,error):
 store=SQLiteJobStore('/var/tmp/dfm11-architecture-comparison/jobs.sqlite')
 jobs=store.load_jobs();by={j.job_id:j for j in jobs};first='bconcat-sqrt-dfm15daen-step_50000-train';sand='sandwich-delayed-dfm11-step_50000-train'
 assert by[first].status==JobStatus.RUNNING and by[sand].status==JobStatus.PENDING
 patches={}
 for j in jobs:
  if j.job_id.startswith('bconcat-sqrt-dfm15daen-') and j.action==Action.TRAIN_UNTIL_STEP and j.status==JobStatus.PENDING:
   patches[j.job_id]=j.with_updates(metadata={**j.metadata,'user_training_pause':True,'qualification_failed':str(error)})
 patches[sand]=by[sand].with_updates(deps=(first,),deps_mode='terminal')
 candidate=normalize_jobs([patches.get(j.job_id,j) for j in jobs]);assert all(_definition(j)==_definition(patches.get(j.job_id,by[j.job_id])) for j in candidate)
 from eval_scheduler.store import _validate_graph
 _validate_graph(candidate)
 with store._transaction(write=True) as db:
  for k,j in patches.items():
   row=db.execute('SELECT status,definition FROM jobs WHERE job_id=?',(k,)).fetchone();assert row['status']=='pending' and row['definition']==_definition(by[k])
  for k,j in patches.items():
   db.execute('UPDATE jobs SET definition=?,deps_mode=? WHERE job_id=?',(_definition(j),j.deps_mode,k));db.execute('DELETE FROM dependencies WHERE job_id=?',(k,));db.executemany('INSERT INTO dependencies VALUES (?,?)',[(k,d) for d in j.deps])
 atomic_write(Path(output)/'fallback.json',dict(time=time.time(),error=str(error),paused=list(patches),next=sand))
