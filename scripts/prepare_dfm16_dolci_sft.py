"""Freeze Dolci RL prompts as verified-answer SFT generation work, not SFT targets."""
import ast,json,subprocess,sys
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
from dfm12.io import load,write_json,file_hash,digest
from scripts.prepare_dfm16_generation_round import Writer,seal,ROOT
from scripts.dfm16_verification import check,VERIFIERS
OLD=Path('data/dfm16/expansion-v1/generation/allenai__Dolci-Instruct-RL-7B').resolve()
OUT=ROOT/'dolci';SOURCE=Path('data/dfm16/expansion-v1/downloads/allenai__Dolci-Instruct-RL-7B').resolve()
def main():
 if (OUT/'summary.json').exists():raise RuntimeError('Frozen output exists')
 prep=load(OLD/'preparation.json');m=load(OLD/'manifest.json');assert file_hash(OLD/'manifest.json')==load(OLD/'readiness.json')['manifest_sha256']
 for name,pin in prep['verifier_pins'].items():
  assert subprocess.check_output(['git','-C',str(VERIFIERS/name),'rev-parse','HEAD'],text=True).strip()==pin
  subprocess.run(['git','-C',str(VERIFIERS/name),'diff','--quiet','HEAD'],check=True)
 sys.path.insert(0,str(VERIFIERS/'open-instruct'))
 from open_instruct.IFEvalG.instructions_registry import INSTRUCTION_DICT
 known=set(INSTRUCTION_DICT)
 w=Writer(OUT/'generation','verified_answers');counts=Counter();ids=set();prompts={};holds=[];smoke=[];instructions=Counter();refs=[]
 for c in m['chunks']:
  f=OLD/c['input'];assert file_hash(f)==c['sha256'];rows=[json.loads(x) for x in f.open()];assert len(rows)==c['rows']
  for r in rows:
   assert r['audit_id'] not in ids;ids.add(r['audit_id']);v=r['verification'];kind=v['kind'];counts['input:'+kind]+=1
   if kind=='code':
    try:
     for t in v['tests']:
      tree=ast.parse(t)
      if not tree.body or not all(isinstance(node,ast.Assert) for node in tree.body):raise ValueError('non_assert_test')
    except (SyntaxError,ValueError) as e:
     holds.append(dict(id=r['id'],reason='invalid_code_test',detail=str(e)[:160],provenance=r['provenance']));counts['invalid_code_test']+=1;continue
   if kind=='ifeval':
    for g in v['constraints']:
     assert len(g['instruction_id'])==len(g['kwargs']) and g['instruction_id']
     for name in g['instruction_id']:assert name in known;instructions[name]+=1
   key=digest(r['messages'])
   if key in prompts:holds.append(dict(id=r['id'],reason='exact_prompt_duplicate',canonical_id=prompts[key],provenance=r['provenance']));counts['exact_prompt_duplicate']+=1;continue
   prompts[key]=r['id'];w.add(r);counts['ready:'+kind]+=1
   if kind in ('code','math') and sum(x['verification']['kind']==kind for x in smoke)<10:smoke.append(r)
   if kind=='reference_review' and len(refs)<10:refs.append(r)
 n=w.finish('queued_for_generation_overlap_required_before_admission');seal(w.path);write_json(w.path/'preparation.json',prep)
 rawfiles={f: pq.read_table(SOURCE/'snapshot'/f,columns=['solution']).column('solution').to_pylist() for f in {r['provenance']['file'] for r in smoke if r['verification']['kind']=='code'}}
 def probe(r):
  v=r['verification'];p=r['provenance'];text=rawfiles[p['file']][p['row']] if v['kind']=='code' else '\\boxed{'+str(v['answer'])+'}'
  try:return dict(id=r['id'],kind=v['kind'],positive_passed=check(text,v),negative_passed=check(text+'\nassert False' if v['kind']=='code' else '\\boxed{__INVALID__}',v))
  except Exception as e:return dict(id=r['id'],kind=v['kind'],error=type(e).__name__+': '+str(e)[:300])
 with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(probe,smoke))
 write_json(OUT/'verifier-smoke.json',results);write_json(OUT/'reference-review-samples.json',refs);write_json(OUT/'duplicate-holds.json',holds)
 files={str(f):file_hash(f) for f in (SOURCE/'snapshot').glob('data/*.parquet')};write_json(OUT/'summary.json',dict(status='sft_generation_prepared_not_generated',counts=dict(counts),ready=n,source=load(SOURCE/'source.json'),source_files=files,old_manifest_sha256=file_hash(OLD/'manifest.json'),verifier_pins=prep['verifier_pins'],instruction_ids=dict(instructions),original_holds=3295,required_before_admission=['code/math/IFEval verification where available','reference-guided semantic audit for other prompts','full-example semantic audit for all tasks','inherited and evaluation overlap; IFBench/IFEval/Tulu/WildChat and math/code source families'],training_ready=False,script_sha256=file_hash(__file__)))
 write_json(OUT/'generation/handoff.json',dict(status='queued_not_started',command=[sys.executable,'-m','audit_pipeline','answers','--root',str(w.path),'--output',str(OUT/'audit'),'--ports','8800,8801,8802,8803,8804,8805,8806,8807','--concurrency','128'],starts_gpu_servers=False))
 print('DOLCI',n,dict(counts),'SMOKE',results,flush=True)
if __name__=='__main__':main()
