"""Clone verified architecture schedules into isolated 24-block experiments."""
import sys,json,copy,sqlite3,subprocess
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import yaml
from eval_scheduler.store import SQLiteJobStore,_validate_graph
from eval_scheduler.model import JobStatus
from eval_scheduler.preflight import check_job
from scripts.prepare_transformer48_eval_plan import replace
root=Path.cwd();remote=str(root).startswith('/work/mimir');db='/var/tmp/node2-b-dfm11/jobs.sqlite' if remote else '/var/tmp/dfm11-architecture-comparison/jobs.sqlite';s=SQLiteJobStore(db);old=s.load_jobs();by={j.job_id:j for j in old}
plan=root/('logs/scheduler/node2_b_dfm11_20261118' if remote else 'logs/scheduler/dfm11_architecture_comparison_20261110');out=plan/'budget24-20261119';out.mkdir(exist_ok=True)
specs=[('bprefixfull','b24','ttarget')] if remote else [('tprefix','t24','ouro'),('sandwich','s24','t24')]
new=[]
def gates(rows,pref):return tuple(j.job_id for j in rows if j.job_id.startswith(pref+'-dfm11-epoch_1-eval-') and j.action.value in ('wait_checkpoint','export_hf','eval_standard','eval_dfm','eval_dfm_ifeval','eval_euroeval','eval_euroeval_batched_ifeval'))
for source,name,prev in specs:
 assert not any(k.startswith(name+'-dfm11-') for k in by)
 template=by[source+'-dfm11-step_50000-train'];m=template.metadata;co=m['cooperative_training'];cmd=co['command'];args=cmd[cmd.index('pretrain.py')+1:]
 cfg=yaml.safe_load(subprocess.check_output([sys.executable,'pretrain.py',*args,'--cfg','job','--resolve'],text=True))
 oldrun=cfg['wandb_run_id'];run=name+'-dfm11-prefixlm-targetonly-epoch1';ckpt=root/'checkpoints'/run;train=root/'logs/training'/run
 pairs=[(m['ckpt_path'],str(ckpt)),(str(Path(co['control_root']).parent),str(train)),(source+'-dfm11',name+'-dfm11'),(oldrun,run)]
 # Replace evaluation output namespaces, which differ from run IDs.
 for j in old:
  if j.job_id.startswith(source+'-dfm11-'):
   for v in [j.log_dir,*[x for x in j.metadata.values() if isinstance(x,str)]]:
    if '/logs/' in v:
     for part in Path(v).parts:
      if ('dfm11' in part.lower() and part not in ('dfm11_architecture_comparison_20261110',) and not part.startswith(source+'-dfm11') and part not in (oldrun,)):
       if ('prefix' in part.lower() or 'sandwich' in part.lower() or 'fullbp' in part.lower()):pairs.append((part,name+'_'+part))
 pairs.append(('B_fullbp_prefix_target', 'B24_prefix_target')) if remote else None
 pairs=list(dict.fromkeys(pairs));cfg=replace(cfg,pairs);cfg.update(run_name=run,wandb_run_id=run,checkpoint_path=str(ckpt),suspend_control_dir=str(train/'control'),lr_auto=False,lr=0.0003)
 if name=='t24':cfg['arch']['n_layers']=24
 elif name=='s24':cfg['arch'].update(prelude_layers=3,core_layers=6,coda_layers=3,recurrence=3)
 else:cfg['arch'].update(H_cycles=2,L_cycles=1,bp_min_steps=4,bp_max_steps=4,bp_warmup_ratio=0.0,cycle_variants='off')
 ckpt.mkdir(parents=True,exist_ok=True);assert not any(ckpt.iterdir());train.mkdir(parents=True,exist_ok=True)
 (out/(name+'.yaml')).write_text(yaml.safe_dump(cfg));resolved=subprocess.check_output([sys.executable,'pretrain.py','--config-path',str(out),'--config-name',name,'--cfg','job','--resolve'],text=True);(out/(name+'-resolved.yaml')).write_text(resolved)
 block=[]
 for j in old:
  if not j.job_id.startswith(source+'-dfm11-'):continue
  md=replace(copy.deepcopy(j.metadata),pairs);md['wandb_run_id']=run;md['user_training_pause']=False
  if 'cooperative_training' in md:
   c=md['cooperative_training'];c.update(command=[cmd[0],'--standalone','--nproc_per_node=8','pretrain.py','--config-path',str(out),'--config-name',name],control_root=str(train/'control'),launcher_settings=co['launcher_settings']);c.pop('disk_handoff_from',None)
  nj=j.with_updates(job_id=j.job_id.replace(source+'-dfm11',name+'-dfm11'),metadata=md,log_dir=replace(j.log_dir,pairs),deps=tuple(d.replace(source+'-dfm11',name+'-dfm11') for d in j.deps),status=JobStatus.PENDING,attempt=0)
  if nj.job_id==name+'-dfm11-step_50000-train':nj=nj.with_updates(deps=gates(old+new,prev),deps_mode='terminal')
  block.append(nj)
 assert len(block)==17632
 for step,prior in [(100000,50000),(150000,100000),(200000,150000),(250000,200000),(300000,250000),(350000,300000),(393732,350000)]:
  tag='epoch_1' if step==393732 else f'step_{step}'
  deps=tuple(x.job_id for x in block if x.job_id.startswith(f'{name}-dfm11-step_{prior}-eval-') and x.action.value in ('wait_checkpoint','export_hf','eval_standard','eval_dfm','eval_dfm_ifeval','eval_euroeval','eval_euroeval_batched_ifeval'))
  block=[x.with_updates(deps=deps,deps_mode='terminal') if x.job_id==f'{name}-dfm11-{tag}-train' else x for x in block]
 new+=block
successor='bprefixfull' if remote else 'embla-prefix';last='b24' if remote else 's24';sid=successor+'-dfm11-step_50000-train';assert by[sid].status==JobStatus.PENDING
changes={sid:gates(new,last)};assert changes[sid]
updated=[j.with_updates(deps=changes[j.job_id],deps_mode='terminal') if j.job_id in changes else j for j in old];_validate_graph(updated+new)
errors={j.job_id:e for j in new if (e:=check_job(j,root))};(out/'preflight.json').write_text(json.dumps(errors));assert not errors,list(errors.items())[:2]
print('preflight passed',len(new),flush=True)
if '--apply' in sys.argv:
 s.set_admin_lock(True)
 try:
  current=s.load_jobs();assert next(j for j in current if j.job_id==sid).status==JobStatus.PENDING
  with sqlite3.connect(s.path) as c,sqlite3.connect(out/'before.sqlite') as b:c.backup(b)
  current=[j.with_updates(deps=changes[j.job_id],deps_mode='terminal') if j.job_id in changes else j for j in current];s.import_jobs(current+new,preserve_runtime=True,require_admin_lock=True)
 finally:s.set_admin_lock(False)
 print('installed',flush=True)
