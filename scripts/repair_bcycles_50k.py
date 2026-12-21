"""Replay failed 50K inference in the next existing B-cycle suspension."""
import argparse,json,sqlite3,time
from pathlib import Path
from eval_scheduler.store import SQLiteJobStore
from eval_scheduler.model import Action,JobStatus
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.preflight import check_artifact_isolation,check_job
from eval_scheduler.checkpoint_windows import sample_groups

def main():
 p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
 root=Path('/work/mimir/HRM-Text');out=root/'logs/repairs/bcycles-50k-20261124';out.mkdir(parents=True,exist_ok=True)
 live=SQLiteJobStore('/var/tmp/node2-b-dfm11/jobs.sqlite')
 if not a.apply:live.backup('/var/tmp/bcycles-50k-repair-simulation-20261124.sqlite')
 store=live if a.apply else SQLiteJobStore('/var/tmp/bcycles-50k-repair-simulation-20261124.sqlite')
 jobs=store.load_jobs();by={j.job_id:j for j in jobs}
 active=by['bcycles-dfm11-step_100000-train'];following=by['bcycles-dfm11-step_150000-train']
 assert active.status==JobStatus.RUNNING and following.status==JobStatus.PENDING
 failed=[j for j in jobs if j.job_id.startswith('bcycles-dfm11-step_50000-') and j.status==JobStatus.FAILED]
 assert len(failed)==393 and all(j.action in (Action.EVAL_DFM,Action.EVAL_EUROEVAL) for j in failed)
 ids=[j.job_id for j in failed];window=dict(ckpt_path=active.metadata['ckpt_path'],ckpt_tag='step_100000',control_root=active.metadata['cooperative_training']['control_root'])
 heads=[j for j in jobs if j.action==Action.WAIT_CHECKPOINT and j.status==JobStatus.PENDING and (j.metadata.get('ckpt_path'),j.metadata.get('ckpt_tag'))==(window['ckpt_path'],window['ckpt_tag'])]
 assert heads
 patches={j.job_id:dict(metadata=dict(j.metadata,evaluation_window=window,repair_reason='50K server cleanup timeout cascade; explicit retry at 100K after admission-deferral fix')) for j in failed}
 patches[following.job_id]=dict(deps=tuple(dict.fromkeys((*following.deps,*ids))))
 for h in heads:patches[h.job_id]=dict(deps=tuple(dict.fromkeys((*h.deps,*ids))),deps_mode='terminal')
 candidates=normalize_jobs([j.with_updates(**patches[j.job_id]) if j.job_id in patches else j for j in jobs])
 isolation=check_artifact_isolation(candidates,root);assert not isolation,isolation[:10]
 errors={j.job_id:err for j in failed if (err:=check_job(j,root))};assert not errors,errors
 if a.apply:
  assert (out/'simulation.json').exists()
  assert not store.get_admin_lock()
  store.backup('/var/tmp/bcycles-50k-live-before-repair-20261124.sqlite');store.set_admin_lock(True)
 try:
  store.update_jobs(patches)
  with store._transaction(write=True) as db:
   deferred=[dict(r) for k in ids for r in db.execute('SELECT * FROM watchdog_deferred WHERE job_id=?',(k,))]
   db.executemany('DELETE FROM watchdog_deferred WHERE job_id=?',[(k,) for k in ids])
  store.update_jobs({k:dict(status='pending',attempt=0) for k in ids})
  after={j.job_id:j for j in store.load_jobs()};assert after[active.job_id]==active
  assert all(after[k].status==JobStatus.PENDING for k in ids)
  assert set(ids)<=set(after[following.job_id].deps)
  with sqlite3.connect(store.path) as db:
   db.row_factory=sqlite3.Row;groups=sample_groups(db,window,{})
  assert {g['ckpt_tag'] for g in groups}=={'step_50000','step_100000'}
  receipt=dict(applied=a.apply,time=time.time(),retries=len(ids),failed_ids=ids,window=window,groups=groups,active_trainer_unchanged=True,checkpoint_heads=[h.job_id for h in heads],next_training_gate=following.job_id,archived_deferrals=deferred,isolation_issues=isolation,input_errors=errors)
  (out/('installed.json' if a.apply else 'simulation.json')).write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k] for k in ['applied','retries','window','groups','active_trainer_unchanged']}),flush=True)
 finally:
  if a.apply:store.set_admin_lock(False)
if __name__=='__main__':main()
