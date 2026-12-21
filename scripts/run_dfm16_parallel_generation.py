"""Source audit then full eligible translation campaign using audit_pipeline."""
import argparse,subprocess,sys
from pathlib import Path
from dfm12.io import load,rows,write_json,file_hash,lock
from scripts.prepare_dfm16_ultradata_accepted import verified_rows
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

def command(kind,root,output):
 return [sys.executable,'-m','audit_pipeline',kind,'--root',str(root),'--output',str(output),'--model','google/gemma-4-26B-A4B-it','--ports','8800,8801,8802,8803','--concurrency','128']

def run(root):
 if root.name=='multisynt-prompts' and root.parent.name=='gated-gpu-work-v1-20261204':
  clear=load(root.parent.parent/'multisynt-capped-v1-20261204/overlap-clearance.json')
  if clear.get('selection_sha256')!=file_hash(root/'selected-generation/manifest.json'):raise ValueError('Missing row-level overlap proof')
  return load(root/'completion.json')
 with lock(root/'.stages.lock'):
  source=root/'source-audit';subprocess.run(command('audit',source,source/'audit'),check=True)
  if load(source/'audit/pipeline/state.json')['phase']!='complete':raise RuntimeError('Source audit incomplete')
  accepted=set()
  for c in load(source/'manifest.json')['chunks']:
   valid,_=verified_rows(c,source);accepted.update(r['audit_id'] for r in valid)
  selected=root/'selected-generation';receipt=selected/'selection.json';pin=file_hash(source/'manifest.json')
  if receipt.exists():
   previous=load(receipt)
   if previous['source_manifest_sha256']!=pin or previous['accepted_ids']!=sorted(accepted):raise RuntimeError('Selection changed on restart')
  else:
   w=Writer(selected,'parallel_translation');seen=set()
   for c in load(root/'all-generation/manifest.json')['chunks']:
    f=root/'all-generation'/c['input']
    if file_hash(f)!=c['sha256']:raise RuntimeError('Changed translation input')
    for r in rows(f):
     if r['audit_id'] in accepted:w.add(r);seen.add(r['audit_id'])
   if seen!=accepted:raise RuntimeError('Unmatched source audit accept')
   n=w.finish();publish_audit_manifest(selected,w.chunks);write_json(selected/'tokenizer.json',load(root/'all-generation/tokenizer.json'))
   write_json(receipt,dict(rows=n,source_manifest_sha256=pin,accepted_ids=sorted(accepted),training_ready=False))
  subprocess.run(command('answers',selected,root/'results'),check=True)
  state=load(root/'results/pipeline/state.json')
  if state['phase']!='complete':raise RuntimeError('Translation campaign incomplete')
  policy=load(root/'stage-policy.json') if (root/'stage-policy.json').exists() else dict(status='paragraph_generation_complete_not_admitted',pending=['independent bilingual review','native-original provenance and inherited/evaluation overlap','sentence/span alignment and accepted-pair materialization'])
  write_json(root/'completion.json',dict(policy,counts=state['counts'],source_audit_accepts=len(accepted),training_ready=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);run(p.parse_args().root.resolve())
