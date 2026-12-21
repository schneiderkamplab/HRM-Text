"""Provision owned shared servers only after training and scheduler ownership ends."""
import os,sys,time,subprocess
import os
os.environ.setdefault('DFM_REPLICA_COUNT', '4')
from pathlib import Path
from dfm12.io import load,write_json,lock
from dfm12.european_campaign import available
ROOT=Path('data/dfm16/open-work-v1-20261130').resolve()
def owners():
 result=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit() or int(p.name)==os.getpid():continue
  try:a=[v.decode(errors='replace') for v in (p/'cmdline').read_bytes().split(b'\0') if v]
  except OSError:continue
  if 'eval_scheduler' in a and 'run' in a and '--gpus' in a:
   selection=a[a.index('--gpus')+1:a.index('--gpus')+2]
   if selection and all(x.isdigit() and int(x)>=4 for x in selection[0].split(',')):continue
  if ('eval_scheduler' in a and 'run' in a) or any(Path(x).name in ('pretrain.py','torchrun') for x in a) or any(x in ('training_suspend.launcher','training_suspend.supervisor') for x in a):result.append(int(p.name))
 return result

def main():
 state=ROOT/'server-handoff';state.mkdir(exist_ok=True)
 with lock(state/'.lock'):
  stable=0
  while True:
   busy=owners();free,devices=available(4);stable=stable+1 if free and not busy else 0
   write_json(state/'status.json',dict(phase='waiting_for_training_and_scheduler_release',pid=os.getpid(),owner_pids=busy,gpus_free=free,stable_checks=stable,no_training_interruption=True))
   if stable>=3:break
   time.sleep(30)
  model='/work/dfm/.home/.cache/huggingface/hub/models--google--gemma-4-26B-A4B-it/snapshots/4d7ae4984b7db7de8f8457170b3f1a419ee76d52'
  directory=state/f'servers-{time.time_ns()}';cmd=[sys.executable,'-m','scripts.serve_dfm13_26b_isolated','--root',str(directory),'--model-path',model,'--environment','/home/ucloud/miniforge3/envs/audit']
  with (state/'server-launch.log').open('a') as log:proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'PATH':'/home/ucloud/miniforge3/envs/hrm/bin:'+os.environ.get('PATH',''),'PYTHONPATH':'.:scripts'},start_new_session=True)
  write_json(state/'status.json',dict(phase='owned_servers_starting',pid=os.getpid(),server_pid=proc.pid,root=str(directory),command=cmd,client_concurrency=128))
  try:
   while proc.poll() is None:
    final=ROOT/'prepared-audits/launch-state.json'
    if not (ROOT/'independent-audits-v1-20261204/gemma-only.request').exists() and final.exists() and load(final).get('phase') in ('complete_without_sampling','failed'):
     (directory/'stop.request').touch();proc.wait(timeout=300);break
    time.sleep(30)
   write_json(state/'status.json',dict(phase='servers_stopped',exit_code=proc.returncode,root=str(directory),no_training_interruption=True))
  finally:
   if proc.poll() is None:(directory/'stop.request').touch()
if __name__=='__main__':main()
