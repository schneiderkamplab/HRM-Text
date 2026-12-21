"""Offline, read-only replay of every completed GLM row before a versioned recovery."""
import asyncio,os
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from dfm12.io import load,rows,write_json,file_hash,lock
from scripts.dfm16_story_calibration import sha,immutable
from scripts.dfm16_glm_fullscale_adapter import FullscaleGenerate
ROOT=Path('data/dfm16/english-production-fullscale-v1-20261030').resolve()
OUT=Path('data/dfm16/open-work-v1-20261130/simplestories/recovery-v1').resolve()
class ReplayBlocked(RuntimeError):pass
class Calls:
 async def call(self,fn,*args,**kw):
  if fn is immutable:
   path,value=args
   if not Path(path).exists():raise ReplayBlocked('Missing immutable artifact: '+str(path))
   if load(path)!=value:raise ReplayBlocked('Changed immutable artifact: '+str(path))
   return None
  return fn(*args,**kw)
class NoNetwork:
 async def post(self,*args,**kwargs):raise ReplayBlocked('Network forbidden during replay')
class Replay(FullscaleGenerate):
 model='zai-org/GLM-5.3-Flash'
 def begin(self,row,stage,attempt,request):
  path=self.stage_path(row,stage,attempt);pin=sha(dict(row=row,model=self.model,request=request))
  if path.exists():
   record=load(path)
   if record['pin']!=pin:raise ReplayBlocked('Request/input mismatch: '+stage+' attempt '+str(attempt))
   self.checked+=1;return {k:v for k,v in record.items() if k!='pin'}
  intent=path.with_suffix('.intent.json')
  if intent.exists():
   if load(intent)['pin']!=pin:raise ReplayBlocked('Interrupted intent mismatch: '+stage)
   return dict(pin=pin,error='interrupted_dispatch_unresolved')
  raise ReplayBlocked('Current implementation would dispatch a new request: '+stage)
 def finish_stage(self,*args):raise ReplayBlocked('Stage write forbidden during replay')
 def commit(self,item,result):self.captured=result
async def replay(job):
 a=Replay(ROOT/'production',ROOT/'production/audit','offline');counts=Counter();issues=[];folder=a.output/job['job_id'];a.verify_receipt(job,folder);history={r['audit_id']:r for r in rows(folder/'results.jsonl')}
 for row in rows(ROOT/'production'/job['input']):
  a.captured=None;a.checked=0
  try:
   await a.process((job['job_id'],row),NoNetwork(),Calls(),Calls())
   if a.captured!=history[row['audit_id']]:raise ReplayBlocked('Final result differs from completed journal')
   counts['identical_rows']+=1;counts['matched_stage_requests']+=a.checked
  except Exception as e:counts['replay_holds']+=1;issues.append(dict(id=row['id'],error=type(e).__name__+': '+str(e)[:300]))
 result=dict(job_id=job['job_id'],counts=dict(counts),issues=issues,input_sha256=job['sha256']);write_json(OUT/'chunks'/f"{job['job_id']}.json",result);return result

def part(job):return asyncio.run(replay(job))
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 with lock(OUT/'.lock'):
  assignment=load(ROOT/'dual-generation/assignment.json');jobs=[j for j in assignment['plans']['glm'] if (ROOT/'production/audit'/j['job_id']/'receipt.json').exists()];counts=Counter();completed=0;errors=[]
  write_json(OUT/'policy.json',dict(network=False,original_writes=False,scope='All completed GLM-assigned chunks; current adapter reconstruction of original requests and outcomes',assignment_sha256=file_hash(ROOT/'dual-generation/assignment.json'),adapter_sha256=file_hash('scripts/dfm16_glm_fullscale_adapter.py'),code_sha256=file_hash(__file__)))
  with ProcessPoolExecutor(max_workers=8) as pool:
   futures={pool.submit(part,j):j['job_id'] for j in jobs}
   for f in as_completed(futures):
    try:r=f.result();counts.update(r['counts']);completed+=1
    except Exception as e:errors.append(dict(job_id=futures[f],error=type(e).__name__+': '+str(e)[:250]))
    write_json(OUT/'status.json',dict(phase='replaying',pid=os.getpid(),completed_chunks=completed,total_chunks=len(jobs),counts=dict(counts),errors=errors))
  write_json(OUT/'status.json',dict(phase='replay_complete' if not errors and not counts['replay_holds'] else 'replay_mismatch_requires_recovery',completed_chunks=completed,total_chunks=len(jobs),counts=dict(counts),errors=errors,automatic_resume=False))
if __name__=='__main__':main()
