"""Operator-controlled, checkpoint-verified queue handoff for the sqrt ablations."""
import argparse,csv,hashlib,json,re,sqlite3,sys,time
csv.field_size_limit(16*1024*1024)
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from training_suspend.protocol import atomic_write,read_json,submit,validate_process
from eval_scheduler.store import SQLiteJobStore,_definition,_job,_validate_graph
from eval_scheduler.model import read_plan,Action,JobStatus,Job
from eval_scheduler.progress_policy import normalize_jobs
from eval_scheduler.runtime import stop_request_path

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--node',choices=['dfm','mimir'],required=True);ap.add_argument('phase',choices=['request','verify-stop','publish']);a=ap.parse_args()
 out=ROOT/'logs/repairs'/('mimir-cross-sqrt-20261126' if a.node=='mimir' else 'dfm-cross-sqrt-fullbp-20261126')
 r=read_json(out/'preflight.json');assert not r['errors'] and not r['collisions'] and not r['artifact_flow']
 assert (out/'additions.tsv').exists() and read_json(out/'runtime-verified.json')['status']=='passed'
 assert '5 passed' in (out/'parity.log').read_text()
 assert hashlib.sha256((out/'training.yaml').read_bytes()).hexdigest()==r['config_sha256']
 store=SQLiteJobStore(Path(r['database']))
 old=Job.from_row(json.loads(r['predecessor_definition']));control=Path(old.metadata['cooperative_training']['control_root']);active=Path(read_json(control/'active.json')['control_dir'])
 owner='sqrt LR experiment priority 2026-11-26\n'
 if a.phase=='request':
  assert not (out/'handoff-request.json').exists()
  assert not (control/'hold').exists() and not (active/'hold').exists() and not (control/'stop.request').exists()
  with (control/'training.log').open('rb') as f:f.seek(max(0,f.seek(0,2)-200000));tail=f.read().decode(errors='replace')
  counts=re.findall(r'(\d+)/1139289',tail);assert counts
  step=int(counts[-1])+10
  previous=read_json(active/'suspend_ready.json') if (active/'suspend_ready.json').exists() else None
  policy=read_json(control/'watchdog-policy.json') if (control/'watchdog-policy.json').exists() else None
  atomic_write(out/'handoff-request.json',dict(control=str(control),active=str(active),step=step,previous=previous,policy=policy,requested_at=time.time()))
  atomic_write(stop_request_path(Path(r['plan'])),dict(source='sqrt-priority-handoff',time=time.time()))
  atomic_write(control/'hold',owner);atomic_write(active/'hold',owner)
  submit(active,[step]);print('requested suspension',step,flush=True)
 elif a.phase=='verify-stop':
  request=read_json(out/'handoff-request.json');assert request['active']==str(active)
  ready=read_json(active/'suspend_ready.json');assert ready['step']>=request['step'] and ready['ready_at']>=request['requested_at']
  state=read_json(Path(ready['checkpoint']));assert state['checkpoint_kind']=='regular' and state['step']==ready['step']
  assert (control/'hold').read_text()==owner and (active/'hold').read_text()==owner
  from training_suspend.recovery import verify_payload
  proof=verify_payload(Path(ready['checkpoint']).parent/('fsdp2_'+state['tag']))
  atomic_write(out/'handoff-checkpoint.json',dict(ready=ready,state=state,proof=proof,verified_at=time.time()))
  if request['policy']:atomic_write(control/'watchdog-policy.json',dict(request['policy'],enabled=False))
  atomic_write(control/'stop.request','Scheduled model switch\n');print('verified checkpoint; requested managed stop',state['step'],flush=True)
 else:
  request=read_json(out/'handoff-request.json');saved=read_json(out/'handoff-checkpoint.json')
  identities=saved['ready']['ranks']+[read_json(control/'launcher.json')['identity'],read_json(control/'supervisor.json')['owner']]
  for ident in identities:
   try:validate_process(ident)
   except (OSError,RuntimeError):continue
   raise RuntimeError(f'Owned process still alive: {ident}')
  assert stop_request_path(Path(r['plan'])).exists()
  additions=read_plan(out/'additions.tsv')
  with store._transaction() as db:
   assert not db.execute('select job_id from jobs where token is not null').fetchall(),'Claims remain'
   current=list(map(_job,store._rows(db)))
   pred=next(j for j in current if j.job_id==r['predecessor'])
   assert _definition(pred)==r['predecessor_definition'],'Predecessor definition changed'
  md=dict(pred.metadata);md.update(resume_from_tag=saved['state']['tag'],resume_ckpt_path=str(Path(saved['ready']['checkpoint']).parent),user_training_pause=False)
  md.pop('watchdog_reattach',None);md['cooperative_training']=dict(md['cooperative_training'],scheduled_disk_resume=True)
  pred=pred.with_updates(metadata=md,deps=tuple(r['final_gpu_gate']),deps_mode='terminal',status=JobStatus.PENDING,attempt=0)
  candidate=normalize_jobs([pred if j.job_id==pred.job_id else j for j in current]+additions);_validate_graph(candidate)
  original={j.job_id:j for j in current};byid={j.job_id:j for j in candidate}
  assert all(_definition(byid[k])==_definition(v) for k,v in original.items() if k!=pred.job_id),'Unexpected normalization change'
  with store._transaction(write=True) as db:
   assert not db.execute('select locked from administration where singleton=1').fetchone()[0]
   assert not db.execute('select job_id from jobs where token is not null').fetchall()
   assert db.execute('select definition from jobs where job_id=?',(pred.job_id,)).fetchone()[0]==r['predecessor_definition']
   assert not db.execute('select job_id from jobs where job_id like ?',(r['prefix']+'-%',)).fetchall()
   p=byid[pred.job_id]
   db.execute('update jobs set definition=?,deps_mode=?,status=?,attempt=0 where job_id=?',(_definition(p),p.deps_mode,'pending',p.job_id))
   db.execute('delete from dependencies where job_id=?',(p.job_id,));db.executemany('insert into dependencies values (?,?)',[(p.job_id,d) for d in p.deps])
   pos=db.execute('select max(position)+1 from jobs').fetchone()[0]
   for i,j in enumerate(additions):
    j=byid[j.job_id]
    db.execute('insert into jobs values (?,?,?,?,?,?,?,?,?)',(j.job_id,pos+i,_definition(j),j.deps_mode,int(j.action==Action.EVAL_EUROEVAL and j.name.startswith('valeu-')),'pending',0,j.log_dir,None))
    db.executemany('insert into dependencies values (?,?)',[(j.job_id,d) for d in j.deps])
  assert (active/'hold').read_text()==owner
  atomic_write(control/'hold','Scheduled model switch; resume from disk\n');(active/'hold').unlink()
  if request['policy']:atomic_write(control/'watchdog-policy.json',request['policy'])
  watchdog=Path('/var/tmp/hrm-weekend-watchdog/config.json');cfg=read_json(watchdog)
  if r['control_root'] not in cfg['control_roots']:cfg['control_roots'].append(r['control_root'])
  atomic_write(watchdog,cfg)
  receipt=dict(published=True,rows=len(additions),predecessor=pred.job_id,predecessor_checkpoint=saved['state']['tag'],new_run=r['run'],time=time.time(),stop_still_set=True)
  atomic_write(out/'publication.json',receipt);print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
