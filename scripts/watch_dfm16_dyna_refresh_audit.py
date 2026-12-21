"""One-shot dependency handoff into audit_pipeline; no HTTP inference scheduler."""
import os,time,json,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
from dfm12.io import load,write_json,lock
from audit_pipeline.dfm14 import Audit
from scripts.prepare_dfm16_dyna_refresh import ROOT
PORTS=list(range(8800,8804))
def health(port):
 try:
  r=requests.get(f'http://127.0.0.1:{port}/v1/models',timeout=2);r.raise_for_status();models=r.json()['data'];return any(m['id']==Audit.model and m.get('max_model_len',0)>=8192 for m in models)
 except (requests.RequestException,ValueError,KeyError,TypeError):return False

def state(phase,**extra):write_json(ROOT/'workflow-status.json',dict(phase=phase,pid=os.getpid(),time=time.time(),**extra))
def main():
 with lock(ROOT/'.workflow.lock'):
  try:
   if (ROOT/'completed.json').exists():state('complete_without_sampling');return
   while not (ROOT/'inherited-overlap-summary.json').exists():state('waiting_for_inherited_overlap');time.sleep(30)
   if load(ROOT/'inherited-overlap-summary.json')['status']!='complete':raise RuntimeError('Inherited overlap contains unresolved source pools')
   if not (ROOT/'novel-summary.json').exists():
    state('staging_novel_targets');subprocess.run([sys.executable,'scripts/stage_dfm16_dyna_novel.py'],check=True)
   while True:
    with ThreadPoolExecutor(max_workers=8) as pool:ready=list(pool.map(health,PORTS))
    if all(ready):break
    state('waiting_for_matching_shared_audit_servers',ports=PORTS,ready=ready,model=Audit.model,starts_gpu_servers=False);time.sleep(30)
   state('semantic_audit_running',model=Audit.model)
   handoff=load(ROOT/'audit-handoff.json');subprocess.run(handoff['command'],check=True)
   assert load(ROOT/'audit/pipeline/state.json')['phase']=='complete'
   state('materializing_and_tokenizing_accepted');subprocess.run([sys.executable,'scripts/finish_dfm16_dyna_refresh.py'],check=True)
   state('complete_without_sampling')
  except BaseException as e:state('failed',error=type(e).__name__+': '+str(e)[:500]);raise
if __name__=='__main__':main()
