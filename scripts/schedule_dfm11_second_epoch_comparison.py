"""Continue completed matched-objective runs after the 24-block comparisons."""
import sys,json,copy,sqlite3,subprocess
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import yaml
from eval_scheduler.store import SQLiteJobStore,_validate_graph
from eval_scheduler.model import JobStatus
from eval_scheduler.preflight import check_job
from scripts.prepare_transformer48_eval_plan import replace
R=Path.cwd();S=SQLiteJobStore('/var/tmp/dfm11-architecture-comparison/jobs.sqlite');old=S.load_jobs();by={j.job_id:j for j in old};O=R/'logs/scheduler/dfm11_architecture_comparison_20261110/epoch2-comparison-20261119';O.mkdir(exist_ok=True)
assert (R/'data/sampled_dfm11/epoch_1/inst_start.npy').exists()
new=[];previous='s24-dfm11'
def gates(rows,prefix,tag):return tuple(j.job_id for j in rows if j.job_id.startswith(prefix+'-'+tag+'-eval-') and j.action.value in ('wait_checkpoint','export_hf','eval_standard','eval_dfm','eval_dfm_ifeval','eval_euroeval','eval_euroeval_batched_ifeval'))
for src in ['bprefix','sandwich','tprefix']:
 prefix=src+'-e2-dfm11';assert not any(j.job_id.startswith(prefix+'-') for j in old)
 t=by[src+'-dfm11-epoch_1-train'];m=t.metadata;co=m['cooperative_training'];ckpt=m['ckpt_path'];state=json.loads((Path(ckpt)/'checkpoint_state_epoch_1.json').read_text());assert state['step']==393997
 cmd=co['command'];cfg=yaml.safe_load(subprocess.check_output([sys.executable,'pretrain.py',*cmd[cmd.index('pretrain.py')+1:],'--cfg','job','--resolve'],text=True));control=R/'logs/training'/prefix/'control';control.parent.mkdir(exist_ok=True)
 cfg.update(epochs=2,training_total_steps=None,stop_after_step=None,resume_checkpoint_path=ckpt,resume_checkpoint_tag='epoch_1',reset_ema_on_resume=False,suspend_control_dir=str(control),suspend_after_steps=list(range(400000,800000,50000)),lr_min_ratio=1.0,lr_rewarm_steps=0)
 # BP warmup was completed in epoch one; do not stretch it by doubling epochs.
 if src=='bprefix':cfg['arch'].update(bp_warmup_ratio=0.0,bp_min_steps=8,bp_max_steps=8)
 (O/(prefix+'.yaml')).write_text(yaml.safe_dump(cfg));resolved=subprocess.check_output([sys.executable,'pretrain.py','--config-path',str(O),'--config-name',prefix,'--cfg','job','--resolve'],text=True);(O/(prefix+'-resolved.yaml')).write_text(resolved)
 prevdeps=gates(old+new,previous,'epoch_1' if previous=='s24-dfm11' else 'epoch_2');assert prevdeps
 for n,target in enumerate([400000,450000,500000,550000,600000,650000,700000,750000,787994]):
  final=n==8;stag='epoch_1' if final else 'step_'+str(min((n+1)*50000,350000));tag='epoch_2' if final else 'step_'+str(target)
  source=[j for j in old if j.job_id.startswith(src+'-dfm11-'+stag+'-')];assert len(source)==2204
  pairs=[(src+'-dfm11-'+stag,prefix+'-'+tag),('/'+stag+'/', '/'+tag+'/')]
  # Replace export/checkpoint tags only in cloned metadata; retain checkpoint root and run identity.
  block=[]
  for j in source:
   md=replace(copy.deepcopy(j.metadata),pairs)
   def tags(x):
    if isinstance(x,str):return x.replace(stag,tag)
    if isinstance(x,list):return [tags(v) for v in x]
    if isinstance(x,dict):return {k:tags(v) for k,v in x.items()}
    return x
   # Target paths/tags are redirected, while source configs and immutable scripts stay intact.
   for k,v in list(md.items()):
    if k not in ('cooperative_training','wandb_run_id','run_name','ckpt_path','resume_ckpt_path') and not ('config' in k or 'manifest' in k or k in ('workdir','plan_dir','vllm_python')):md[k]=tags(v)
   md.update(ckpt_path=ckpt,ckpt_tag=tag,eval_step=target,eval_epoch=2.0 if final else 1+(target-393997)/393997,xl_boundary=target,user_training_pause=False)
   if j.action.value=='train_until_step':
    c=md['cooperative_training'];c.update(command=[cmd[0],'--standalone','--nproc_per_node=8','pretrain.py','--config-path',str(O),'--config-name',prefix],control_root=str(control),launcher_settings=co['launcher_settings'],final_boundary=final);c.pop('disk_handoff_from',None)
    md.update(stop_after_step=target,resume_from_tag='epoch_1' if n==0 else 'step_'+str(target-50000 if not final else 750000),resume_ckpt_path=ckpt)
    if final:
     md['completion_checkpoint_tag']='epoch_2';c['finalize_command']=[sys.executable,str(R/'scripts/finalize_transformer48_epoch.py'),str(S.path),ckpt,'2']
    else:c.pop('finalize_command',None);md.pop('completion_checkpoint_tag',None)
   nj=j.with_updates(job_id=j.job_id.replace(src+'-dfm11-'+stag,prefix+'-'+tag),metadata=md,log_dir=tags(replace(j.log_dir,pairs)),deps=tuple(d.replace(src+'-dfm11-'+stag,prefix+'-'+tag) for d in j.deps),status=JobStatus.PENDING,attempt=0)
   if j.action.value=='train_until_step':nj=nj.with_updates(deps=prevdeps,deps_mode='terminal')
   block.append(nj)
  new+=block;prevdeps=gates(block,prefix,tag)
 previous=prefix
successor='embla-prefix-dfm11-step_50000-train';assert by[successor].status==JobStatus.PENDING
updated=[j.with_updates(deps=prevdeps,deps_mode='terminal') if j.job_id==successor else j for j in old];_validate_graph(updated+new)
errors={j.job_id:e for j in new if (e:=check_job(j,R))};(O/'preflight.json').write_text(json.dumps(errors));assert not errors,list(errors.items())[:2]
print('PREFLIGHT',len(new),flush=True)
if '--apply' in sys.argv:
 S.set_admin_lock(True)
 try:
  current=S.load_jobs();assert next(j for j in current if j.job_id==successor).status==JobStatus.PENDING
  with sqlite3.connect(S.path) as c,sqlite3.connect(O/'before.sqlite') as b:c.backup(b)
  current=[j.with_updates(deps=prevdeps,deps_mode='terminal') if j.job_id==successor else j for j in current];S.import_jobs(current+new,preserve_runtime=True,require_admin_lock=True)
 finally:S.set_admin_lock(False)
 print('INSTALLED',flush=True)
