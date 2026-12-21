"""Recover original ARC split by exact grids; never admit evaluation-family tasks."""
import re,json,subprocess
from pathlib import Path
from collections import Counter,defaultdict
from dfm12.io import load,rows,digest,write_json,file_hash
ROOT=Path('data/dfm16/open-work-v1-20261130');OLD=Path('data/dfm16/synlogic-generation-v2-20261130')
def signature(question):
 grids=[(m[0].lower(),json.loads(m[1])) for m in re.findall(r'^(Input|Output): (\[\[.*\]\])\s*$',question,re.M)]
 return digest(grids)
def main():
 ref=ROOT/'arc-reference';pin=subprocess.check_output(['git','-C',str(ref),'rev-parse','HEAD'],text=True).strip();index=defaultdict(list)
 for split in ('training','evaluation'):
  for f in sorted((ref/'data'/split).glob('*.json')):
   d=load(f);pairs=[]
   for x in d['train']:pairs.extend([('input',x['input']),('output',x['output'])])
   for x in d['test']:pairs.append(('input',x['input']))
   index[digest(pairs)].append(dict(split=split,id=f.stem,sha256=file_hash(f),answer=d['test'][0]['output'] if len(d['test'])==1 else [x['output'] for x in d['test']]))
 result=[];counts=Counter();out=ROOT/'arc';out.mkdir(exist_ok=True)
 for p in sorted((OLD/'holds').glob('[0-9]*.jsonl')):
  for r in rows(p):
   if r['verification']['task']!='arc_agi':continue
   matches=index.get(signature(r['messages'][-1]['content']),[]);state='unmatched_original_task'
   if any(m['split']=='evaluation' for m in matches):state='excluded_official_evaluation'
   elif len(matches)==1 and matches[0]['answer']==r['verification']['game']['answer']:state='original_training_reference_confirmed_pending_benchmark_policy'
   elif matches:state='ambiguous_or_reference_mismatch'
   counts[state]+=1;result.append(dict(id=r['id'],disposition=state,matches=matches))
 write_json(out/'reconciliation.json',dict(counts=dict(counts),rows=result,reference_revision=pin,reference_repo='https://github.com/fchollet/ARC-AGI',training_ready=False));print(dict(counts))
if __name__=='__main__':main()
