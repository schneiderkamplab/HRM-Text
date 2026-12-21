"""Reconcile two historical accepts, preserve defects, and prepare clean residuals."""
import copy,json
from pathlib import Path
from dfm12.io import load,rows,write_json,file_hash,digest
from scripts.prepare_dfm16_ultradata_accepted import verified_rows
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_decisions import tokenize_source
from scripts.prepare_dfm16_atomic import key
SOURCE=Path('data/dfm16/expansion-v1/converted/allenai__atomic').resolve()
OUT=Path('data/dfm16/atomic-accepted-v1-20261130').resolve()
def main():
 if (OUT/'prepared.json').exists():raise RuntimeError('Frozen output exists')
 OUT.mkdir(parents=True,exist_ok=True);manifest=load(SOURCE/'manifest.json');assert file_hash(SOURCE/'manifest.json')==load(SOURCE/'readiness.json')['manifest_sha256'];accepted=[]
 for c in manifest['chunks']:
  a,counts=verified_rows(c,SOURCE);accepted+=a
 assert len(accepted)==2
 seeds={r['id']:r for r in rows('data/dfm16/expansion-v1/downloads/allenai__atomic/unique-train-relations.jsonl')};candidates={};clean=[];corrections=[]
 for r in accepted:
  s=seeds[r['id']];tail=s['plausible_completions'][0];assert len(s['plausible_completions'])==1
  if r['messages'][-1]['content'].endswith('\\'):
   v=copy.deepcopy(r);v['messages'][-1]['content']=v['messages'][-1]['content'][:-1];v['id']=v['audit_id']=digest(['atomic-terminal-backslash-repair-v1',r['id']]);v['provenance']['parent_audit_id']=r['id'];v['provenance']['correction']='Removed exactly one stray terminal backslash; semantic wording unchanged';corrections.append(v);tail=tail[:-1]
  else:clean.append(r)
  candidates[key(s['event'],s['relation'],tail)]=r['id']
 inherited=Path('data/dfm14/knowledge-pilot-v1/atomic-train-relations.jsonl');overlap=[]
 for r in rows(inherited):
  for tail in r['plausible_completions']:
   k=key(r['event'],r['relation'],tail)
   if k in candidates:overlap.append(candidates[k])
 write_json(OUT/'corrected-candidates-before-overlap.json',corrections)
 clean=[r for r in clean if r['id'] not in overlap];corrections=[r for r in corrections if r['provenance']['parent_audit_id'] not in overlap]
 w=Writer(OUT/'correction-audit','commonsense');[w.add(r) for r in corrections];w.finish('ready_for_reaudit')
 f=OUT/'input/direct/00000.jsonl';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in clean))
 write_json(OUT/'historical-accepts.json',accepted);write_json(OUT/'conversion.json',dict(counts=dict(direct=len(clean)),repeat=1,sampling=False));meta=load('data/dfm15/native-reasoning-v2/sampled_dfm15/metadata.json')['tokenizer_info'];assert file_hash(meta['tokenizer_path'])=='12bac982b793c44b03d52a250a9f0d0b666813da566b910c24a6da0695fd11e6';tokenize_source(OUT,meta,128)
 write_json(OUT/'grooming.json',dict(historical_accepts=2,unchanged_prepared=len(clean),corrected_pending_reaudit=len(corrections),inherited_overlap=overlap,inherited_sha256=file_hash(inherited),original_manifest_sha256=file_hash(SOURCE/'manifest.json'),manual_assessment='Provisional assistant-manual inspection: kick event supports plausible desire to get even; mouth movement example has a stray trailing backslash; after correction its triple duplicates inherited data, so it is excluded instead of re-audited.',script_sha256=file_hash(__file__),training_ready=False,sampled=False))
 print('ATOMIC',load(OUT/'prepared.json'),flush=True)
if __name__=='__main__':main()
