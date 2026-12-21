"""Verify and report the multilingual source audit; never apply exclusions."""
import csv,hashlib,json,sqlite3,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from dfm12.io import load,write_json,file_hash
from scripts.audit_dfm15_helpful_inventory import ROOT
from scripts.audit_dfm15_helpful_groups import Screen
from scripts.queue_dfm16_stories_qwen import audited_records
POSITIVE={'policy_refusal','benign_request_refusal','moderation_classification','moralizing_redirection_in_history','operational_policy_refusal_in_history','ai_medical_disclaimer','ai_political_identity_disclaimer','ai_disclaimer_with_answer'}
def main():
 stage=ROOT/'group-screen';adapter=Screen(stage,stage/'audit','https://api.odincore.ai/v1');adapter.model='odin-2-large'
 for job in load(stage/'manifest.json')['chunks']:adapter.verify_receipt(job,stage/'audit'/job['job_id'])
 list(audited_records(stage))
 protocol=load(ROOT/'group-protocol.json')
 for p,h in protocol['individual_result_pins'].items():assert file_hash(Path(p))==h
 assert file_hash(ROOT/'samples.json')==protocol['source_samples_sha256']
 samples=load(ROOT/'samples.json');byid={r['id']:r for r in samples};votes={};mode={}
 for row in load(stage/'inputs.json'):
  assert row['evidence']['examples']==[dict(id=i,prompt=byid[i]['prompt'],response=byid[i]['response']) for i in row['sample_ids']]
 assert file_hash(Path('scripts/audit_dfm15_helpful_groups.py'))==protocol['script_sha256']
 individual=load(ROOT/'individual-completed.json');groups=load(ROOT/'group-results.json')
 for r in individual:votes[r['input_id']]=r['review']['decision'];mode[r['input_id']]='individual'
 for g in groups:
  for i in g['sample_ids']:
   assert i not in votes;votes[i]=g['decision'];mode[i]='family_group'
 assert set(votes)==set(byid)
 manual=load(ROOT/'manual-adjudications.json');assert len({r['id'] for r in manual})==len(manual);manualby={r['id']:r for r in manual}
 pending=[i for i,v in votes.items() if v in ('reject','unresolved') and i not in manualby]
 if pending:raise ValueError('Manual follow-up pending: '+str(pending))
 sub=[]
 for prefix in ['subsource','extra-subsource','charter-subsource']:
  ss=load(ROOT/(prefix+'-samples.json'));ll=load(ROOT/(prefix+'-manual-labels.json'));assert {r['id'] for r in ss}=={r['id'] for r in ll};sub.extend(ss)
 alltargets=samples+sub;seen=set();source_counts=Counter();manifest=load(Path('data/dfm15-daen/v1/sources.json'));ends=np.array([e['end'] for e in manifest['entries']],dtype=np.uint64);base=Path(manifest['sampled']['15']);fields=('inst_start','inst_len','resp_start','resp_len');arrays={k:np.load(base/'epoch_0'/f'{k}.npy',mmap_mode='r') for k in fields}
 for r in alltargets:
  c=tuple(r['coords']);assert c not in seen;seen.add(c);assert c==tuple(int(arrays[k][r['epoch_row']]) for k in fields)
  e=manifest['entries'][int(np.searchsorted(ends,c[0],side='right'))];assert e['name']==r['source'];assert c[0]+c[1]<=e['end'] and c[2]+c[3]<=e['end']
  assert hashlib.sha256((r['prompt']+'\0'+r['response']).encode()).hexdigest()==r['text_sha256'];source_counts[r['source']]+=1
 assert max(source_counts.values())<=10
 inv=load(ROOT/'inventory.json');other=load(ROOT/'other-epoch-census.json');admitted={r['family'] for r in inv if r['admitted_targets']}
 assert {r['family'] for r in samples}==admitted
 for v in other.values():assert {f for f,n in v['counts'].items() if n}==admitted
 raw=load(ROOT/'mixed-origin-samples.json');rawlabels=load(ROOT/'mixed-origin-manual-labels.json');assert {r['id'] for r in raw}=={r['id'] for r in rawlabels}
 labels=manual+load(ROOT/'subsource-manual-labels.json')+load(ROOT/'extra-subsource-manual-labels.json')+load(ROOT/'charter-subsource-manual-labels.json')+rawlabels
 sources={r['id']:r for r in alltargets+raw}
 for r in labels:r.setdefault('family',sources[r['id']]['family']);r.setdefault('source',sources[r['id']].get('source',sources[r['id']].get('path')))
 write_json(ROOT/'all-manual-labels.json',labels)
 usage=Counter();responses=0;intents=0;missing=0
 for folder in [ROOT/'screen/audit/stages',ROOT/'group-screen/audit/stages']:
  for p in folder.glob('*/*.intent.json'):
   intents+=1
   if not p.with_name(p.name.replace('.intent.json','.json')).exists():missing+=1
  for p in folder.glob('*/*.json'):
   if '.intent.' in p.name:continue
   r=load(p)
   if 'response' in r:
    responses+=1;u=r['response'].get('usage',{});usage.update({k:u.get(k,0) for k in ['prompt_tokens','completion_tokens']})
 start=(ROOT/'screen-protocol.json').stat().st_mtime
 with sqlite3.connect('data/dfm16/staged-stories-v3-20261029/odin-requests.sqlite') as c:
  sends=c.execute('SELECT sent,status FROM sends WHERE sent>=? ORDER BY sent',(start,)).fetchall()
 left=0;peak=0
 for right,(stamp,_) in enumerate(sends):
  while sends[left][0]<=stamp-60:left+=1
  peak=max(peak,right-left+1)
 assert peak<=100
 counts=Counter(r['label'] for r in labels);positivefamilies=sorted({r['family'] for r in labels if r['label'] in POSITIVE})
 known=[r for r in load(ROOT.parent/'source-review-v1/labels.json') if r['label'].startswith('confirmed_') or r['label']=='ai_medical_disclaimer']
 checks=[dict(id=r['id'],prior_label=r['label'],screen= votes[r['id']],mode=mode[r['id']]) for r in known]
 report=dict(status='sample_based_all_admitted_family_audit_complete',languages='all; no language restrictions; package suffixes are not per-row language certificates',inventory_families=len(inv),admitted_families=len(admitted),not_admitted_families=len(inv)-len(admitted),epoch_target_counts={'0':len(arrays['inst_start']),**{k:v['targets'] for k,v in other.items()}},broad_samples=len(samples),targeted_named_subsource_samples=len(sub),raw_provenance_samples=len(raw),total_sampled_examples=len(alltargets)+len(raw),individual_reviews=len(individual),group_reviews=len(groups),individual_verdicts=dict(Counter(r['review']['decision'] for r in individual)),group_verdicts=dict(Counter(r['decision'] for r in groups)),manual_full_context_examples=len(labels),manual_categories=dict(counts),positive_families=positivefamilies,prior_definite_controls=checks,max_actual_targets_per_named_source=max(source_counts.values()),sources_removed=0,training_rows_removed=0,usage=dict(usage),journaled_provider_responses=responses,dispatch_intents_without_final_stage_record=missing,shared_ledger_window_requests=len(sends),shared_ledger_window_peak_per_rolling_minute=peak,shared_ledger_window_incomplete=sum(status is None for _,status in sends),historical_rate_estimate_DKK=(usage['prompt_tokens']*6.25+usage['completion_tokens']*25)/1e6,limitations=['Small samples cannot establish absence or estimate source-wide prevalence.','Odin grouping gives one verdict for all sampled examples of a family, not independent per-example judgments.','Manual assessments are provisional assistant-manual, not independent human certification.','First individual run stopped on SQLite lock contention; immutable results retained and remaining samples resumed in grouped stage after indexing send timestamps.','Shared-ledger reservations include discovery, retries and potentially other work in this time interval; incomplete sends may have missing usage. Historical cost rates are estimates, not a current invoice.','Raw provenance counts, tokenized targets and repeated epoch occurrences are distinct; no mappings or exclusions have been applied.'])
 write_json(ROOT/'summary.json',report)
 with (ROOT/'family-coverage.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['family','epoch_0_targets','epoch_1_targets','epoch_2_targets','sampled_targets','manual_categories'])
  for r in inv:w.writerow([r['family'],r['admitted_targets'],other['1']['counts'][r['family']],other['2']['counts'][r['family']],r['sampled'],';'.join(sorted({l['label'] for l in labels if l['family']==r['family']}))])
 pins={str(p):file_hash(p) for p in [*ROOT.glob('*.json'),*(ROOT/'content-lineage').glob('*.json')] if p.name!='verification.json'}
 write_json(ROOT/'verification.json',dict(status='passed',coordinates_and_hashes_checked=len(alltargets),unique_coordinates=len(seen),all_epoch_family_sets_equal=True,group_chunk_receipts_verified=True,full_sample_review_coverage=True,flagged_samples_adjudicated=True,peak_requests_per_rolling_minute=peak,pins=pins))
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
