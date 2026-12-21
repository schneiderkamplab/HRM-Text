"""Exact native-target overlap scan of inherited source pools, with resumable receipts."""
import argparse,hashlib,json,os
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,as_completed
import numpy as np
from dfm12.io import load,write_json,file_hash,lock
from scripts.prepare_dfm16_dyna_refresh import ROOT,signature
FIELDS=('inst_start','inst_len','resp_start','resp_len')
WEIGHTS=np.array([1000003,1000033,1000037,1000039,1000081,1000099,1000117,1000121,1000133,1000151],dtype=np.uint64)

def signatures(a,t,ix):
 il=a['inst_len'][ix].astype(np.uint64);rl=a['resp_len'][ix].astype(np.uint64);start=a['inst_start'][ix].astype(np.uint64);rs=a['resp_start'][ix].astype(np.uint64)
 sig=il*WEIGHTS[0]+rl*WEIGHTS[1]
 for j in range(4):sig+=t[start+np.minimum(j,il-1)].astype(np.uint64)*WEIGHTS[2+j];sig+=t[rs+np.minimum(j,rl-1)].astype(np.uint64)*WEIGHTS[6+j]
 return sig

def legacy_part(path):
 p=Path(path);a={k:np.load(p/(k+'.npy'),mmap_mode='r') for k in (*FIELDS,'tokens')};rows=[]
 for i in range(len(a['inst_start'])):
  st,il,rs,rl=(int(a[k][i]) for k in FIELDS);inst=a['tokens'][st:st+il].tolist();resp=a['tokens'][rs:rs+rl].tolist();ids=np.array(inst+resp,dtype=np.uint32)
  rows.append(dict(path=str(p),index=i,inst_len=il,resp_len=rl,signature=signature(inst,resp),sha256=hashlib.sha256(ids.tobytes()).hexdigest()))
 return rows

def init(target_file,pin):
 global SIGS,HASHES,PIN
 target=load(target_file);SIGS=np.unique(np.array([r['signature'] for r in target],dtype=np.uint64));HASHES={r['sha256'] for r in target};PIN=pin

def scan(job):
 number,path=job;dest=ROOT/'inherited-overlap'/f'{number:05}.json'
 if dest.exists():
  r=load(dest)
  if r['target_pin']!=PIN or r['path']!=path:raise ValueError('Changed overlap inputs')
  if r['status']=='complete':return r
 r=dict(path=path,target_pin=PIN,status='complete',targets=0,prefilter_matches=0,matches=[])
 try:
  p=Path(path);t=np.load(p/'tokens.npy',mmap_mode='r');assert t.dtype in (np.dtype('uint32'),np.dtype('int32')), f'Unsupported token dtype {t.dtype}'
  roots=[(None,p)];bounds=None
  if not (p/'inst_start.npy').exists() and (p/'epoch_0').exists():
   ranges=sorted((x['start'],x['end']) for x in load('data/dfm15-daen/v1/sources.json')['entries'] if x['path']==path)
   assert ranges and all(a[1]==b[0] for a,b in zip(ranges,ranges[1:]));bounds=(ranges[0][0],ranges[-1][1]);roots=[(e,p/f'epoch_{e}') for e in range(3)];r['special_layout']='conditioned targets in epoch indices; restricted to declared source token intervals'
  for epoch,index_root in roots:
   a={k:np.load(index_root/(k+'.npy'),mmap_mode='r') for k in FIELDS};n=len(a['inst_start']);assert all(len(v)==n for v in a.values())
   for lo in range(0,n,250000):
    hi=min(n,lo+250000);il=a['inst_len'][lo:hi];rl=a['resp_len'][lo:hi];keep=(il>0)&(rl>0)&(il+rl<=4097)
    if bounds:keep&=(a['inst_start'][lo:hi]>=bounds[0])&(a['inst_start'][lo:hi]<bounds[1])
    ix=np.flatnonzero(keep)+lo;r['targets']+=len(ix)
    if not len(ix):continue
    assert np.all(a['inst_start'][ix]+a['inst_len'][ix]<=len(t));assert np.all(a['resp_start'][ix]+a['resp_len'][ix]<=len(t))
    sig=signatures(a,t,ix);j=np.searchsorted(SIGS,sig);found=(j<len(SIGS))&(SIGS[np.minimum(j,len(SIGS)-1)]==sig)
    for i in ix[found]:
     r['prefilter_matches']+=1;st,il,rs,rl=(int(a[k][i]) for k in FIELDS)
     ids=t[st:rs+rl] if rs==st+il else np.concatenate((t[st:st+il],t[rs:rs+rl]));assert np.all(ids>=0), 'Negative token ID';h=hashlib.sha256(ids.astype(np.uint32,copy=False).tobytes()).hexdigest()
     if h in HASHES:r['matches'].append(dict(index=int(i),epoch=epoch,sha256=h))
 except (OSError,ValueError,AssertionError,IndexError) as e:r.update(status='unresolved',error=type(e).__name__+': '+str(e)[:350])
 write_json(dest,r);return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=32);p.add_argument('--aggregate-only',action='store_true');args=p.parse_args()
 with lock(ROOT/'.overlap.lock'):
  new=load(ROOT/'target-fingerprints.json');legacy=ROOT/'legacy-accepted-target-fingerprints.json'
  if not legacy.exists():
   parts=[]
   for source in load('logs/dfm16/dyna-audit-sample-20261027/accepted-summary.json')['sources']:parts.extend(str(p.parent) for p in Path(source['tokenized_path']).glob('*/*/inst_len.npy'))
   with ThreadPoolExecutor(max_workers=16) as pool:old=[r for part in pool.map(legacy_part,parts) for r in part]
   assert len(old)==17532;write_json(legacy,old)
  old=load(legacy);target=ROOT/'combined-target-fingerprints.json';write_json(target,new+old);pin=file_hash(target)
  paths={x['path'] for x in load('data/dfm15-daen/v1/sources.json')['entries']}
  additions=load('data/dfm16/decisions-v1/preparation_summary.json')['sources']+[load('data/dfm16/hetionet/prepared.json')]
  for a in additions:paths.update(str(p.parent) for p in Path(a['tokenized_path']).rglob('inst_len.npy'))
  jobs=list(enumerate(sorted(paths)));write_json(ROOT/'inherited-source-pools.json',dict(paths=sorted(paths),target_pin=pin,scope='Full inherited source pools, potentially broader than sampled selections; conservative exact duplicate removal. No semantic/near-duplicate guarantee.'))
  results=[]
  if args.aggregate_only:
   def read_receipt(job):
    number,path=job;r=load(ROOT/'inherited-overlap'/f'{number:05}.json')
    assert r['target_pin']==pin and r['path']==path, 'Receipt identity mismatch'
    return r
   with ThreadPoolExecutor(max_workers=args.workers) as pool:results=list(pool.map(read_receipt,jobs))
  else:
   with ProcessPoolExecutor(max_workers=args.workers,initializer=init,initargs=(target,pin)) as pool:
    for f in as_completed([pool.submit(scan,j) for j in jobs]):
     r=f.result();results.append(r)
     if len(results)%100==0 or r['status']!='complete':print('scanned',len(results),'/',len(jobs),r['status'],r['path'],flush=True)
  matches={m['sha256'] for r in results for m in r['matches']};unresolved=[r for r in results if r['status']!='complete'];old_dup=sum(x['sha256'] in matches for x in old);new_dup=sum(x['sha256'] in matches for x in new)
  write_json(ROOT/'inherited-overlap-summary.json',dict(status='complete' if not unresolved else 'unresolved',source_pools=len(jobs),targets_scanned=sum(r['targets'] for r in results),matching_hashes=sorted(matches),new_unique_targets_matched=new_dup,legacy_accepted_targets_matched=old_dup,legacy_remaining_targets=len(old)-old_dup,unresolved=unresolved,target_pin=pin,scope='Exact rendered native target overlap against inherited full source pools; not semantic deduplication',training_ready=False));print('OVERLAP',len(jobs),'pools; new matched',new_dup,'legacy matched',old_dup,'unresolved',len(unresolved),flush=True)
if __name__=='__main__':main()
