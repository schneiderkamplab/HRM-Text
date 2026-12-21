"""Preparation-completion handoff to existing continuous audit runtime."""
import os,sys,time,subprocess
from pathlib import Path
from dfm12.io import load,write_json,lock
from scripts.prepare_dfm16_open_work import alias
from scripts.run_dfm16_parallel_generation import command
ROOT=Path('data/dfm16/open-work-v1-20261130').resolve()
def run():
 out=ROOT/'prepared-audits';out.mkdir(exist_ok=True)
 with lock(out/'.lock'):
  multisynt_enabled=not (ROOT/'multisynt/subsampling-required.json').exists()
  dyna_enabled=not (ROOT/'dyna-raw/subsampling-required.json').exists()
  prep=[ROOT/'atlas/preparation-status.json']+([ROOT/'dyna-raw/status.json'] if dyna_enabled else [])+([ROOT/'multisynt/status.json'] if multisynt_enabled else [])
  def retry_active():
   for name in (('multisynt','atlas') if multisynt_enabled else ('atlas',)):
    f=ROOT/name/'cpu-retry-launch.json'
    if f.exists():
     proc=Path('/proc')/str(load(f)['pid'])/'cmdline'
     try:
      if b'retry_dfm16_cpu_preparation.py' in proc.read_bytes():return True
     except OSError:pass
   return False
  while retry_active() or any(not p.exists() or load(p).get('phase') not in ('complete','complete_with_holds','failed') for p in prep):
   write_json(out/'preparation-wait.json',dict(phase='waiting_for_full_preparation',pid=os.getpid()));time.sleep(30)
  sources=([ROOT/'dyna-raw/audit-inputs'] if dyna_enabled else [])+([ROOT/'multisynt'/s/'audit-inputs' for s in ('MT-Reasoning','MT-Nemotron-CC','MT-HPLT2c')] if multisynt_enabled else [])+[ROOT/'atlas/full-dolci-eu-with-fo-nn'];results=[]
  for i,src in enumerate(sources):
   if not (src/'manifest.json').exists():results.append(dict(source=str(src),status='held_no_manifest'));continue
   stage=out/('atlas-priority-v1' if src.name=='full-dolci-eu-with-fo-nn' else f'{i:02}');n=alias(src,stage/'inputs')
   try:subprocess.run(command('audit',stage/'inputs',stage/'results'),check=True);results.append(dict(source=str(src),rows=n,status='audited',state=load(stage/'results/pipeline/state.json')))
   except subprocess.CalledProcessError as e:results.append(dict(source=str(src),rows=n,status='failed',exit_code=e.returncode))
   write_json(out/'results.json',results)
  capped=ROOT/'multisynt-capped-v1-20261204'
  if capped.exists():
   while not (capped/'status.json').exists() or load(capped/'status.json').get('phase') not in ('complete','complete_with_holds','failed'):
    write_json(out/'capped-preparation-wait.json',dict(phase='waiting_for_capped_preparation',pid=os.getpid()));time.sleep(30)
   for name in ('MT-Reasoning','MT-Nemotron-CC','MT-HPLT2c','MT-Reasoning-Prompts'):
    src=capped/name/'audit-inputs';stage=out/('capped-'+name)
    if not (src/'manifest.json').exists():results.append(dict(source=str(src),status='held_no_manifest'));continue
    n=alias(src,stage/'inputs')
    try:subprocess.run(command('audit',stage/'inputs',stage/'results'),check=True);results.append(dict(source=str(src),rows=n,status='audited'))
    except subprocess.CalledProcessError as e:results.append(dict(source=str(src),rows=n,status='failed',exit_code=e.returncode))
    write_json(out/'results.json',results)
   # Prompt generation remains an explicit queue dependency until source-family
   # overlap is cleared; do not silently bypass the frozen selection policy.
   write_json(capped/'generation-queue.json',dict(status='queued_pending_source_overlap',rows_ceiling=50000,source_audit=str(out/'capped-MT-Reasoning-Prompts/results'),inputs=str(capped/'MT-Reasoning-Prompts/generation-inputs'),required_clearance=str(capped/'overlap-clearance.json'),training_ready=False))
  prompts=ROOT/'multisynt/MT-Reasoning-Prompts/generation-inputs'
  if multisynt_enabled and (prompts/'manifest.json').exists():
   stage=out/'mt-prompts-generation';alias(ROOT/'multisynt/MT-Reasoning-Prompts/audit-inputs',stage/'source-audit');alias(prompts,stage/'all-generation')
   write_json(stage/'stage-policy.json',dict(status='answers_generated_not_admitted',pending=['independent answer correctness and translation fidelity review','inherited and evaluation overlap']))
   try:subprocess.run([sys.executable,'scripts/run_dfm16_parallel_generation.py','--root',str(stage)],check=True);results.append(dict(source=str(prompts),status='generated_pending_independent_audit'))
   except subprocess.CalledProcessError as e:results.append(dict(source=str(prompts),status='generation_failed',exit_code=e.returncode))
  if capped.exists() and (capped/'MT-Reasoning-Prompts/generation-inputs/manifest.json').exists():
   from scripts.watch_dfm16_gated_gpu_work import cleared
   manifest=capped/'MT-Reasoning-Prompts/generation-inputs/manifest.json'
   while not cleared(capped/'overlap-clearance.json',manifest):
    write_json(out/'ordering-wait.json',dict(phase='waiting_for_multisynt_overlap_before_atlas',pid=os.getpid()));time.sleep(30)
   stage=ROOT/'gated-gpu-work-v1-20261204/multisynt-prompts'
   alias(capped/'MT-Reasoning-Prompts/audit-inputs',stage/'source-audit')
   alias(manifest.parent,stage/'all-generation')
   audit=stage/'source-audit/audit'
   if not audit.exists():audit.symlink_to(out/'capped-MT-Reasoning-Prompts/results',target_is_directory=True)
   subprocess.run([sys.executable,'scripts/run_dfm16_parallel_generation.py','--root',str(stage)],check=True)
  write_json(out/'results.json',results)
  (out/'results/pipeline').mkdir(parents=True,exist_ok=True);write_json(out/'results/pipeline/state.json',dict(phase='complete',counts={r['source']:r['status'] for r in results},training_ready=False,holds=[r for r in results if r['status']!='audited']))
if __name__=='__main__':run()
