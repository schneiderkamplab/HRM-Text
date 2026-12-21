"""Verify prepared manifests and publish handoffs, without launching GPU work."""
import json,sys,shutil
from pathlib import Path
from dfm12.io import load,write_json,file_hash,rows
ROOT=Path('data/dfm16/generation-preparations-v1-20261130').resolve()
def main():
 checked=[];handoffs=[]
 for manifest in sorted(ROOT.glob('parallel/*/*/manifest.json'))+sorted(ROOT.glob('trustllm/*/manifest.json'))+sorted(ROOT.glob('dolci/generation/manifest.json')):
  root=manifest.parent;m=load(manifest);seen=set();n=0
  for c in m['chunks']:
   f=root/c['input'];assert file_hash(f)==c['sha256'];part=list(rows(f));assert len(part)==c['rows']
   for r in part:assert r['audit_id'] not in seen;seen.add(r['audit_id'])
   n+=len(part)
  assert file_hash(manifest)==load(root/'readiness.json')['manifest_sha256'];checked.append(dict(root=str(root),rows=n,manifest_sha256=file_hash(manifest)))
  generation=root.name=='generation';handoffs.append(dict(root=str(root),rows=n,phase='answers' if generation else 'audit',status=m['status'],command=[sys.executable,'-m','audit_pipeline','answers' if generation else 'audit','--root',str(root),'--output',str(root/'audit'),'--ports','8800,8801,8802,8803,8804,8805,8806,8807','--concurrency','128'],requirements=['Existing compatible endpoint ownership/capacity check','Select source-audit accepted IDs and reconcile source family overlap before executing parallel/TrustLLM generation'] if generation and 'dolci' not in str(root) else ['Existing compatible endpoint ownership/capacity check'],starts_gpu_servers=False))
 for root in sorted((ROOT/'parallel').iterdir()):
  if not root.is_dir():continue
  docs={r['family']:r['source']['text'] for r in rows(root/'documents.jsonl')};gen=load(root/'generation/manifest.json');a=load(root/'source-audit/manifest.json');assert sum(c['rows'] for c in gen['chunks'])==sum(c['rows'] for c in a['chunks'])
  for c in gen['chunks']:
   for r in rows(root/'generation'/c['input']):
    p=r['provenance'];lo,hi=p['source_offsets'];assert docs[p['document_family']][lo:hi]==r['verification']['source_span'];assert r['verification']['target_language']=='en'
 write_json(ROOT/'handoffs.json',dict(jobs=handoffs,execute_automatically=False,reason='Preparation only; source audits and endpoint ownership required. Use existing audit_pipeline, not a new scheduler.'))
 raw=list(rows('data/dfm16/dyna-refresh-v2-20261130/raw-source-worklist.jsonl'));components={(r['repo'],r['file']):r for r in rows('docs/reports/dyna-source-scan-20261130/components.jsonl')}
 work=[]
 for r in raw:
  c=components.get((r['repo'],r['file']),{});work.append(dict(r,known_columns=c.get('columns'),source_rows=c.get('file_rows'),prepared_stage='pinned_file_and_schema_work_package',next_step='Document acquisition and selection, inherited/evaluation-family overlap, then native exact reconstruction transforms and source audit',dedup_family=[r['repo'],r['component']],raw_continuation_allowed=r['repo']=='danish-foundation-models/danish-dynaword',automatic_admission=False))
 (ROOT/'dyna-raw-work-packages.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in work))
 for name in ['multisynt-audit-queue-20261130.jsonl','nvidia-agentic-followups-20261130.jsonl']:
  shutil.copy2(ROOT.parent/name,ROOT/name)
 write_json(ROOT/'verification.json',dict(checked_manifests=checked,source_spans_verified=True,unique_ids_verified=True,dyna_work_packages=len(work),software={str(p):file_hash(p) for p in Path('scripts').glob('*dfm16*') if p.name in ['prepare_dfm16_generation_round.py','prepare_dfm16_dolci_sft.py','groom_dfm16_atomic_residuals.py','finalize_dfm16_generation_preparations.py']},training_ready=False))
 print('VERIFIED',len(checked),'MANIFESTS',sum(x['rows'] for x in checked),'occurrences (source audits and generation share IDs)')
if __name__=='__main__':main()
