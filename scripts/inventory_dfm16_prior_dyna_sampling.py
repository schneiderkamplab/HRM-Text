"""Prior conversion source evidence; absence from available records is not proof of no use."""
from pathlib import Path
from collections import defaultdict,Counter
from dfm12.io import load,rows,write_json,file_hash
from dfm12.cpu_transforms import SELECTION
ROOT=Path('data/dfm16/open-work-v1-20261130/dyna-raw')
def main():
 evidence=defaultdict(list)
 names={'nl':'dutch','no':'norwegian','sv':'swedish','is':'icelandic','fo':'faroese'}
 for lang,components in SELECTION.items():
  repo='SlayerLab/polish-dynaword' if lang=='pl' else 'danish-foundation-models/'+names[lang]+'-dynaword'
  for component in components:evidence[repo,component].append(dict(kind='documented_prior_conversion_selection',source='dfm12/cpu_transforms.py',sha256=file_hash('dfm12/cpu_transforms.py'),note='Positive historical selection evidence; original DFM12 per-file receipts are not present at data/dfm12'))
 plans=[]
 for base in ('data/dfm14','data/dfm13'):
  plans.extend(Path(base).glob('*/file-plan.json'))
 for plan in plans:
  v=load(plan);jobs=v if isinstance(v,list) else v.get('jobs',[])
  for job in jobs:
   repo=job.get('source',{}).get('repo','');f=job.get('file','')
   if 'dynaword' not in repo or not f.startswith('data/'):continue
   out=job.get('output')
   if not out:continue
   p=Path(out)/'receipt.json'
   if not p.exists():continue
   receipt=load(p);counts=receipt.get('counts',{});selected=sum(n for k,n in counts.items() if isinstance(n,int) and (k=='sampled' or k.startswith('transform:') or k in ('transforms','documents','document','transformation')))
   evidence[repo,f.split('/')[1]].append(dict(kind='prior_preparation_receipt',receipt=str(p),sha256=file_hash(p),counts=counts,outputs=receipt.get('outputs'),selected_row_indicator=selected))
 result=[];counts=Counter()
 for row in rows('data/dfm16/generation-preparations-v1-20261130/dyna-raw-work-packages.jsonl'):
  ev=evidence.get((row['repo'],row['component']),[])
  status='prior_conversion_evidence_exclude_from_unused_source_refresh' if ev else 'prior_sampling_not_yet_resolved'
  counts[status]+=1;result.append(dict(repo=row['repo'],component=row['component'],file=row['file'],revision=row['revision'],classification=status,evidence=ev,upstream_age_irrelevant=True,eligibility_confirmed=False))
 write_json(ROOT/'prior-source-sampling-inventory.json',dict(definition='Unused in earlier pre-DFM16 training/conversion sampling; upstream creation/change date does not determine eligibility',counts=dict(counts),rows=result,evidence_sources=[str(p) for p in plans],limitations=['Missing history is unknown, never automatically unused','Repackaged/renamed sources and non-Dyna original routes still require lineage reconciliation','Current DFM16 preparation and ten-row inspection previews do not themselves disqualify a source']))
 print(dict(counts))
if __name__=='__main__':main()
