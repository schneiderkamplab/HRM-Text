"""Freeze SynLogic generation inputs with benchmark-family separation and receipts."""
import ast,json,subprocess,sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dfm12.io import load,write_json,file_hash,lock
OLD=Path('data/dfm16/expansion-v1/generation/MiniMaxAI__SynLogic').resolve()
OUT=Path('data/dfm16/synlogic-generation-v2-20261130').resolve()
VERIFIERS=Path('data/dfm16/expansion-v1/verifiers').resolve()
def held_family(task):return task.startswith(('arc_agi','bbh_','bbeh_','gpqa'))
def part(job):
 n,c=job;src=OLD/c['input'];assert file_hash(src)==c['sha256'];rows=[json.loads(x) for x in src.read_text().splitlines()];assert len(rows)==c['rows'];counts=Counter();samples={};keep=[];held=[];ids=[]
 for r in rows:
  task=r['verification']['task'];assert r['verification']['kind']=='synlogic';assert isinstance(r['verification']['game'],dict);ids.append(r['audit_id']);counts[task]+=1;samples.setdefault(task,r)
  (held if held_family(task) else keep).append(r)
 paths={}
 for name,values in [('chunks',keep),('holds',held)]:
  p=OUT/name/f'{n:05}.jsonl';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in values));paths[name]=dict(path=str(p),sha256=file_hash(p),rows=len(values))
 return dict(original=c,outputs=paths,counts=dict(counts),samples=samples,ids=ids)
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 with lock(OUT/'.lock'):
  prep=load(OLD/'preparation.json');manifest=load(OLD/'manifest.json');assert file_hash(OLD/'manifest.json')==load(OLD/'readiness.json')['manifest_sha256']
  for repo,pin in prep['verifier_pins'].items():
   p=VERIFIERS/repo;assert subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()==pin;subprocess.run(['git','-C',str(p),'diff','--quiet','HEAD'],check=True)
  tree=ast.parse((VERIFIERS/'SynLogic/task2verifier.py').read_text());known={k.value for node in ast.walk(tree) if isinstance(node,ast.Dict) for k in node.keys if isinstance(k,ast.Constant) and isinstance(k.value,str)}
  with ProcessPoolExecutor(max_workers=32) as pool:parts=list(pool.map(part,enumerate(manifest['chunks'])))
  counts=Counter();samples={};ids=set();chunks=[];held=0
  for p in parts:
   for identity in p.pop('ids'):assert identity not in ids;ids.add(identity)
   for task,r in p.pop('samples').items():samples.setdefault(task,r)
   counts.update(p['counts']);o=p['outputs']['chunks'];held+=p['outputs']['holds']['rows']
   if o['rows']:chunks.append(dict(job_id=f'synlogic-v2-{len(chunks):05}',input=str(Path(o['path']).relative_to(OUT)),rows=o['rows'],sha256=o['sha256'],task='verified_answer'))
  assert set(counts)<=known
  write_json(OUT/'manifest.json',dict(status='ready_for_generation',chunks=chunks));write_json(OUT/'tokenizer.json',load(OLD/'tokenizer.json'));write_json(OUT/'preparation.json',dict(prep,counts=dict(input=len(ids),ready=sum(c['rows'] for c in chunks),held_benchmark_family=held),original_preparation=str(OLD/'preparation.json')))
  write_json(OUT/'family-smoke-inputs.json',samples)
  write_json(OUT/'preflight.json',dict(original_manifest_sha256=file_hash(OLD/'manifest.json'),rows=len(ids),ready=sum(c['rows'] for c in chunks),held=held,task_counts=dict(counts),parts=parts,verifier_pins=prep['verifier_pins'],task_registry_coverage_verified=True,unique_ids_verified=True,training_ready=False))
  write_json(OUT/'readiness.json',dict(status='queued_for_generation_and_verification',manifest_sha256=file_hash(OUT/'manifest.json'),benchmark_families_separate=True))
  write_json(OUT/'generation-handoff.json',dict(status='queued_not_started',command=[sys.executable,'-m','audit_pipeline','answers','--root',str(OUT),'--output',str(OUT/'audit'),'--ports','8800,8801,8802,8803,8804,8805,8806,8807','--concurrency','128'],requires='Verified compatible existing endpoints; execute task-specific verifier before semantic audit',starts_gpu_servers=False))
  print('READY',sum(c['rows'] for c in chunks),'HELD',held,'FAMILIES',len(counts),flush=True)
if __name__=='__main__':main()
