"""One-shot endpoint dependency handoff; audit_pipeline owns all inference work."""
import argparse,os,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from dfm12.io import load,write_json,lock
from scripts.watch_dfm16_dyna_refresh_audit import health,PORTS

def competitors():
 found=[]
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
  try:argv=(proc/'cmdline').read_bytes().split(b'\0')
  except (OSError,PermissionError):continue
  if b'audit_pipeline' in argv:found.append(int(proc.name))
  elif any(a.endswith(b'/watch_dfm16_dyna_refresh_audit.py') or a==b'scripts/watch_dfm16_dyna_refresh_audit.py' for a in argv):
   # Accepted-output CPU tokenization must not strand the shared GPU queue.
   state=Path('data/dfm16/dyna-refresh-v2-20261130/audit/pipeline/state.json')
   try:gpu_complete=state.exists() and load(state).get('phase')=='complete'
   except (OSError,ValueError):gpu_complete=False
   if not gpu_complete:found.append(int(proc.name))
 return found

def run(handoff):
 conf=load(handoff);root=handoff.parent
 with lock(root/'.handoff.lock'):
  def state(phase,**kw):write_json(root/'launch-state.json',dict(phase=phase,pid=os.getpid(),time=time.time(),starts_gpu_servers=False,**kw))
  try:
   while True:
    with ThreadPoolExecutor(max_workers=8) as pool:ready=list(pool.map(health,PORTS))
    busy=competitors()
    terminal={'complete','complete_without_sampling','failed','stopped'} if conf.get('dependency_mode')=='terminal' else {'complete'}
    pending=[str(p) for p in map(Path,conf.get('after',[])) if not p.exists() or load(p).get('phase') not in terminal]
    if all(ready) and not busy and not pending:break
    state('waiting_for_matching_endpoints_and_existing_campaigns',ready=ready,ports=PORTS,competing_pids=busy,pending_dependencies=pending);time.sleep(30)
   state('running',command=conf['command']);subprocess.run(conf['command'],check=True)
   result=load(Path(conf['output'])/'pipeline/state.json')
   if result['phase']!='complete':raise RuntimeError('Pipeline did not complete: '+result['phase'])
   state('complete_without_sampling',counts=result['counts'])
  except BaseException as e:state('failed',error=type(e).__name__+': '+str(e)[:500]);raise
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--handoff',type=Path,required=True);run(p.parse_args().handoff.resolve())
