"""Full native-target overlap reconciliation; source pools remain immutable."""
import os,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import Counter
from dfm12.io import load,write_json,file_hash,lock
from scripts import dedup_dfm16_dyna_refresh as scanner
ROOT=Path('data/dfm16/open-work-v1-20261130/prepared-overlap').resolve()
def fingerprint(job):
 number,path=job;out=ROOT/'fingerprints'/f'{number:05}.json'
 if out.exists():return str(out)
 write_json(out,scanner.legacy_part(path));return str(out)
def init(target,pin):
 scanner.ROOT=ROOT;scanner.init(target,pin)
def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 with lock(ROOT/'.controller.lock'):
  items=load('data/dfm16/preparation-followups-20261130.json')['items'];paths=[];sources={}
  for item in items:
   spec=item.get('verified_prepared_totals',{});path=spec.get('tokenized_path')
   if not path:continue
   for p in sorted(Path(path).rglob('inst_len.npy')):paths.append(str(p.parent));sources[str(p.parent)]=item['repo_id']
  write_json(ROOT/'source-pools.json',dict(paths=paths,sources=sources,ledger_sha256=file_hash('data/dfm16/preparation-followups-20261130.json')))
  files={};seen=set();counts=Counter();by_source={}
  with ProcessPoolExecutor(max_workers=16) as pool:
   futures={pool.submit(fingerprint,j):j[0] for j in enumerate(paths)}
   for f in as_completed(futures):files[futures[f]]=f.result();write_json(ROOT/'status.json',dict(phase='fingerprinting',pid=os.getpid(),complete=len(files),pools=len(paths)))
  target=ROOT/'targets.json'
  with target.open('w') as out,(ROOT/'cross-source-duplicates.jsonl').open('w') as dup:
   out.write('[');first=True
   for i,path in enumerate(paths):
    c=by_source.setdefault(sources[path],Counter())
    for r in load(files[i]):
     c['targets']+=1;h=r['sha256']
     if h in seen:c['exact_duplicate_occurrences']+=1;dup.write(json.dumps(r)+'\n');continue
     seen.add(h);c['first_unique_occurrences']+=1
     if not first:out.write(',')
     out.write(json.dumps({k:r[k] for k in ('sha256','signature','inst_len','resp_len')}));first=False
   out.write(']')
  del seen
  write_json(ROOT/'cross-source-summary.json',{k:dict(v) for k,v in by_source.items()});pin=file_hash(target)
  inherited=load('data/dfm16/dyna-refresh-v2-20261130/inherited-source-pools.json')['paths'];done=0;matches=set();errors=[]
  with ProcessPoolExecutor(max_workers=16,initializer=init,initargs=(target,pin)) as pool:
   futures=[pool.submit(scanner.scan,j) for j in enumerate(inherited)]
   for f in as_completed(futures):
    r=f.result();done+=1;counts['targets_scanned']+=r['targets'];matches.update(m['sha256'] for m in r['matches'])
    if r['status']!='complete':errors.append(r)
    if done%100==0:write_json(ROOT/'status.json',dict(phase='inherited_overlap',pid=os.getpid(),complete=done,pools=len(inherited),matches=len(matches),errors=len(errors)))
  write_json(ROOT/'summary.json',dict(status='complete' if not errors else 'unresolved',counts=dict(counts),matching_hashes=sorted(matches),errors=errors,source_counts={k:dict(v) for k,v in by_source.items()},target_pin=pin,scope='Exact native targets against full inherited source pools; no semantic or benchmark-family clearance',sampled=False));write_json(ROOT/'status.json',dict(phase='complete' if not errors else 'unresolved',matching_hashes=len(matches),errors=len(errors)))
if __name__=='__main__':main()
