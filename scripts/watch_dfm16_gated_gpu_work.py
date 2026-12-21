"""Arm bounded work behind explicit provenance receipts, without bypassing holds."""
import os,sys,time,subprocess
import os
os.environ['DFM_REPLICA_COUNT'] = '4'
from pathlib import Path
from dfm12.io import load,write_json,file_hash,lock
from dfm12.european_campaign import available
from scripts.watch_dfm16_open_work_servers import owners
from scripts.watch_dfm16_dyna_refresh_audit import health,PORTS
from scripts.prepare_dfm16_open_work import alias
from scripts.run_dfm16_parallel_generation import command
B=Path('data/dfm16/open-work-v1-20261130').resolve()
ROOT=B/'gated-gpu-work-v1-20261204'
MODEL=Path('/work/dfm/.home/.cache/huggingface/hub/models--google--gemma-4-26B-A4B-it/snapshots/4d7ae4984b7db7de8f8457170b3f1a419ee76d52')
def cleared(receipt,manifest):
 if not receipt.exists() or not manifest.exists():return False
 r=load(receipt)
 return r.get('status')=='complete' and r.get('manifest_sha256')==file_hash(manifest) and r.get('eligible') is True

def main():
 ROOT.mkdir(exist_ok=True)
 with lock(ROOT/'.lock'):
  done=load(ROOT/'completed.json') if (ROOT/'completed.json').exists() else []
  while True:
   cap=B/'multisynt-capped-v1-20261204';raw=B/'dyna-raw-capped-v1'
   ready=[];blocked=[]
   for name,receipt,manifest in [('multisynt-prompts',cap/'overlap-clearance.json',cap/'MT-Reasoning-Prompts/generation-inputs/manifest.json'),('dyna-raw',raw/'prior-source-clearance.json',raw/'audit-inputs/manifest.json')]:
    if name=='multisynt-prompts':continue  # Now owned by prepared audits before Atlas.
    if name in done:continue
    (ready if cleared(receipt,manifest) else blocked).append(name)
   independent=B/'independent-audits-v1-20261204/status.json'
   previous_done=independent.exists() and load(independent).get('phase') in ('complete_not_admitted','failed')
   write_json(ROOT/'status.json',dict(phase='queued_behind_explicit_clearance',pid=os.getpid(),ready=ready,blocked=blocked,completed=done,independent_wave_terminal=previous_done))
   if 'dyna-raw' in done:return
   if not ready or not previous_done:time.sleep(30);continue
   free,_=available(4)
   if not free or owners():time.sleep(30);continue
   server=ROOT/f'servers-{time.time_ns()}'
   with (ROOT/'server.log').open('a') as log:
    proc=subprocess.Popen([sys.executable,'-m','scripts.serve_dfm13_26b_isolated','--root',str(server),'--model-path',str(MODEL),'--environment','/home/ucloud/miniforge3/envs/audit'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   try:
    start=time.monotonic()
    while not all(health(p) for p in PORTS):
     if proc.poll() is not None:raise RuntimeError('Owned gated server exited')
     if time.monotonic()-start>7200:raise TimeoutError('Owned gated server startup')
     time.sleep(15)
    for name in ready:
     stage=ROOT/name
     if name=='dyna-raw':
      alias(raw/'audit-inputs',stage/'inputs');subprocess.run(command('audit',stage/'inputs',stage/'results'),check=True)
     else:
      alias(cap/'MT-Reasoning-Prompts/audit-inputs',stage/'source-audit');alias(cap/'MT-Reasoning-Prompts/generation-inputs',stage/'all-generation')
      # Reuse completed primary prompt verdicts, including exhausted budgets.
      audit=stage/'source-audit/audit'
      if not audit.exists():audit.symlink_to(B/'prepared-audits/capped-MT-Reasoning-Prompts/results',target_is_directory=True)
      subprocess.run([sys.executable,'scripts/run_dfm16_parallel_generation.py','--root',str(stage)],check=True)
      write_json(stage/'independent-review-required.json',dict(status='queued',generator='google/gemma-4-26B-A4B-it',required_judge='Qwen/Qwen3.6-35B-A3B',training_ready=False))
     done.append(name);write_json(ROOT/'completed.json',done)
   finally:
    server.mkdir(exist_ok=True);(server/'stop.request').touch();proc.wait(timeout=300)
   if 'multisynt-prompts' in ready:
    stage=ROOT/'multisynt-prompts'
    subprocess.run([sys.executable,'scripts/run_dfm16_independent_audits.py','--root',str(stage/'independent-audit'),'--campaign-root',str(stage)],check=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  write_json(ROOT/'status.json',dict(phase='failed',pid=os.getpid(),error=type(e).__name__+': '+str(e)[:500]));raise
