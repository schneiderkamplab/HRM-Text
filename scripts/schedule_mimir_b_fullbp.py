"""Insert fixed H2/L3 full-BP PrefixLM B before sampled recursion on Mimir."""
import sys,json,copy,sqlite3,subprocess,os
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import yaml
from eval_scheduler.store import SQLiteJobStore,_validate_graph
from eval_scheduler.model import Job,JobStatus
from eval_scheduler.preflight import check_job
root=Path.cwd();assert str(root)=='/work/mimir/HRM-Text'
s=SQLiteJobStore('/var/tmp/node2-b-dfm11/jobs.sqlite');old=s.load_jobs();by={j.job_id:j for j in old}
assert not any(k.startswith('bprefixfull-dfm11-') for k in by)
out=root/'logs/scheduler/node2_b_dfm11_20261118/b-fullbp-20261119';out.mkdir(exist_ok=True)
pairs=[('bcycles-dfm11','bprefixfull-dfm11'),('B-cycle-prefix-target','B-fullbp-prefix-target'),('B_cycle_prefix_target','B_fullbp_prefix_target'),('cycle-prefix-target','fullbp-prefix-target')]
def remap(x):
 if isinstance(x,str):
  for a,b in pairs:x=x.replace(a,b)
  return x
 if isinstance(x,list):return [remap(v) for v in x]
 if isinstance(x,dict):return {k:remap(v) for k,v in x.items()}
 return x
cfg=yaml.safe_load((root/'logs/scheduler/node2_b_dfm11_20261118/cycles-preparation-20261116/B-cycle-prefix-target.yaml').read_text());cfg=remap(cfg)
cfg['arch'].update(cycle_variants='off',bp_min_steps=8,bp_max_steps=8,bp_warmup_ratio=0.0);cfg['lr_auto']=False;cfg['cycle_variants_prewarm']=False
(out/'B-fullbp-prefix-target.yaml').write_text(yaml.safe_dump(cfg));Path(cfg['checkpoint_path']).mkdir(exist_ok=True);assert not any(Path(cfg['checkpoint_path']).iterdir())
new=[]
for j in old:
 if not j.job_id.startswith('bcycles-dfm11-'):continue
 assert j.status==JobStatus.PENDING
 r=remap(j.to_row());m=remap(copy.deepcopy(j.metadata));m.pop('cycle_sampling',None);m.pop('qualified_bp_budget',None)
 if 'cooperative_training' in m:
  co=m['cooperative_training'];co['command']=[co['command'][0],'--standalone','--nproc_per_node=8','pretrain.py','--config-path',str(out),'--config-name','B-fullbp-prefix-target']
 r['metadata_json']=json.dumps(m);new.append(Job.from_row(r))
first=by['bcycles-dfm11-step_50000-train'];deps=tuple(remap(d) for d in by['bcycles-dfm11-step_50000-train'].deps)
# New first run inherits Transformer epoch-end compute gates; sampled recursion follows new final compute.
finaldeps=tuple(j.job_id for j in new if j.job_id.startswith('bprefixfull-dfm11-epoch_1-eval-') and j.action.value in ('wait_checkpoint','export_hf','eval_standard','eval_dfm','eval_dfm_ifeval','eval_euroeval','eval_euroeval_batched_ifeval'))
assert finaldeps
updated=[j.with_updates(deps=finaldeps,deps_mode='terminal') if j.job_id==first.job_id else j for j in old]
_validate_graph(updated+new)
errors={j.job_id:e for j in new if (e:=check_job(j,root))};(out/'preflight.json').write_text(json.dumps(errors));assert not errors,list(errors.items())[:2]
r=subprocess.run([sys.executable,'pretrain.py','--config-path',str(out),'--config-name','B-fullbp-prefix-target','--cfg','job','--resolve'],capture_output=True,text=True);(out/'resolved.yaml').write_text(r.stdout);assert r.returncode==0,r.stderr
print('preflight passed',len(new),flush=True)
if '--apply' in sys.argv:
 s.set_admin_lock(True)
 try:
  current=s.load_jobs();assert next(j for j in current if j.job_id==first.job_id).status==JobStatus.PENDING
  with sqlite3.connect(s.path) as c,sqlite3.connect(out/'before.sqlite') as b:c.backup(b)
  current=[j.with_updates(deps=finaldeps,deps_mode='terminal') if j.job_id==first.job_id else j for j in current]
  s.import_jobs(current+new,preserve_runtime=True,require_admin_lock=True)
 finally:s.set_admin_lock(False)
 (out/'installed.json').write_text(json.dumps({'jobs':len(new),'run':cfg['run_name'],'preflight':'passed'}));print('installed',flush=True)
