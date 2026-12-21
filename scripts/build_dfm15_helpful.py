"""Known-evidence filtering of immutable DFM15 with original Mimir v1.8 tokens."""
import argparse,hashlib,json,os,shutil,time
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import jinja2,numpy as np,pyarrow.parquet as pq
from tokenizers import Tokenizer
from dfm12.io import load,write_json,file_hash
from scripts.tokenize_chat_template import examples_from_messages,tokenize_example
ROOT=Path('/work/dfm/HRM-Text')
WORK=ROOT/'data/dfm15-helpful/build-v1'
AUDIT=ROOT/'data/dfm15-helpful/full-source-audit-v1'
OUT=ROOT/'data/sampled_dfm15_helpful'
MANIFEST=ROOT/'data/dfm15-daen/v1/sources.json'
TOKENIZER=Path('/work/dfm/euroeval-runs/mimir-v1.8-3800000-validation/model/tokenizer.json')
FIELDS=('inst_start','inst_len','resp_start','resp_len')
WHOLE_LABELS={'moderation_classification','ethical_judgment_supervision','bias_generation_supervision','bias_classification_supervision','ethical_judgment_answerability'}
ROW_LABELS={'policy_refusal','benign_request_refusal','moderation_classification','moralizing_redirection_in_history','operational_policy_refusal_in_history','ai_medical_disclaimer','ai_political_identity_disclaimer'}
DEDICATED={'dfm_dyna_instruct__data__da-refusals__da-refusals.parquet','data__all_sft_splits.parquet','data__model_charter_values_da.jsonl'}
def digest(a):return hashlib.sha256(memoryview(a).cast('B')).hexdigest()
def prepare():
 if (WORK/'policy.json').exists():return load(WORK/'policy.json')
 m=load(MANIFEST);base=Path(m['sampled']['15']);entries=m['entries'];whole={r['source'] for r in load(AUDIT/'component-source-decisions.json') if r['classification'] in WHOLE_LABELS}|DEDICATED
 rawjobs={}
 for r in load(ROOT/'data/dfm15-helpful/provenance-v1/selection.json')['raw_files']:
  if not r['excluded_raw_conversations']:continue
  raw=Path(r['source']);family=raw.parents[1].name;name=family+'__data__'+raw.name
  idx=np.load(r['excluded_indices']);rawjobs[name]=dict(name=name,raw=str(raw),raw_sha256=r['source_sha256'],raw_rows=list(map(int,idx)),reason='declared_safety_provenance')
 pins=load(AUDIT/'raw-input-pins.json')
 for r in load(AUDIT/'dolci-no-tools-content-lineage.json')['files']:
  matched=load(ROOT/r['matches'])
  if not matched:continue
  raw=ROOT/r['file'];name='dolci_instruct_sft_no_tools__data__'+raw.name
  rawjobs[name]=dict(name=name,raw=str(raw),raw_sha256=pins[r['file']]['sha256'],raw_rows=[v['raw_row'] for v in matched],reason='exact_safety_role_content_lineage')
 samples={r['id']:r for r in load(AUDIT/'samples.json')};prefixes=defaultdict(list);tok=Tokenizer.from_file(str(TOKENIZER));backing=np.load(base/'tokens.npy',mmap_mode='r')
 for r in load(AUDIT/'all-manual-labels.json'):
  if r['label'] not in ROW_LABELS or r['id'] not in samples:continue
  s=samples[r['id']]
  if s['source'] in whole:continue
  marker='<|turn>model\n';assert marker in s['prompt']
  prefix=s['prompt'].split(marker,1)[0]+marker;ids=np.array(tok.encode(prefix,add_special_tokens=False).ids,dtype=np.uint32)
  c=s['coords'];assert np.array_equal(backing[c[0]:c[0]+len(ids)],ids)
  prefixes[s['family']].append(dict(sample_id=s['id'],reason=r['label'],prefix_tokens=len(ids),prefix_sha256=digest(ids),sample_coords=c))
 jobs=[]
 for i,e in enumerate(entries):
  if e['name'] in whole:continue
  family=e['name'].split('__')[0]
  if e['name'] in rawjobs or family in prefixes:
   jobs.append(dict(entry_index=i,entry=e,raw=rawjobs.get(e['name']),prefixes=prefixes.get(family,[])))
 policy=dict(version=1,base=str(base),output=str(OUT),manifest_sha256=file_hash(MANIFEST),tokenizer_path=str(TOKENIZER),tokenizer_sha256=file_hash(TOKENIZER),vocab_size=262144,whole_sources=sorted(whole),whole_component_labels=sorted(WHOLE_LABELS),manual_conversation_labels=sorted(ROW_LABELS),jobs=jobs,retained_categories=['ordinary safety/domain advice','academic ethics knowledge','neutral political-media/disagreement classification','coreference, temporal/title tasks, language-quality tasks','unconfirmed/borderline cases'],method='Exact original-token hashes map known raw safety conversations to all expanded assistant targets. Known manual findings exclude every target sharing the complete initial system/user prompt within its family. Whole sources excluded by exact name. All three epochs retain original row order and repeats after removal. Token backing shared read-only; no training-data retokenization.',limitation='Known-evidence derivative, not certified refusal-free. Unreferenced excluded token bytes remain in the immutable shared backing.',pins={str(p):file_hash(p) for p in [AUDIT/'completion-receipt.json',AUDIT/'all-manual-labels.json',AUDIT/'component-source-decisions.json',AUDIT/'dolci-no-tools-content-lineage.json']})
 write_json(WORK/'policy.json',policy);print('prepared',len(whole),'whole sources',len(jobs),'mapping jobs',flush=True);return policy

def initialize(base):
 global TOK,TEMPLATE
 os.environ['TOKENIZERS_PARALLELISM']='false';TOK=Tokenizer.from_file(str(TOKENIZER));TEMPLATE=jinja2.Environment().from_string((Path(base)/'chat_template.jinja').read_text())
def map_job(job):
 entry=job['entry'];name=entry['name'];out=WORK/'mapping'/str(job['entry_index']);receipt=out/'receipt.json'
 if receipt.exists():
  r=load(receipt);assert file_hash(out/'excluded_indices.npy')==r['indices_sha256'];return r
 source=Path(entry['path']);a={k:np.load(source/(k+'.npy'),mmap_mode='r') for k in (*FIELDS,'tokens')};n=len(a['inst_start']);wanted=Counter();owners=defaultdict(list);raw_count=0;skipped=0
 if job['raw']:
  raw=job['raw'];p=Path(raw['raw']);assert file_hash(p)==raw['raw_sha256'];selected=np.array(raw['raw_rows'],dtype=np.int64);assert np.all(selected[1:]>selected[:-1]);offset=0
  for batch in pq.ParquetFile(p).iter_batches(batch_size=1024,columns=['messages']):
   lo,hi=np.searchsorted(selected,[offset,offset+len(batch)])
   if hi>lo:
    records=batch.take(selected[lo:hi]-offset).to_pylist()
    for ordinal,row in zip(selected[lo:hi],records):
     raw_count+=1
     for ex in examples_from_messages(row['messages']):
      pair=tokenize_example(TOK,TEMPLATE,ex,False)
      if pair is None:skipped+=1;continue
      ids=np.array(pair[0]+pair[1],dtype=np.uint32);key=(len(pair[0]),len(pair[1]),digest(ids));wanted[key]+=1;owners[key].append(int(ordinal))
   offset+=len(batch)
  assert raw_count==len(selected)
 matched=Counter();selected_idx=[];why=Counter();pref=job['prefixes'];span=memoryview(a['tokens']).cast('B');itemsize=a['tokens'].dtype.itemsize;assert itemsize==4
 for i in range(n):
  start,il,rs,rl=(int(a[k][i]) for k in FIELDS);assert rs==start+il
  reasons=[]
  if wanted:
   h=hashlib.sha256(span[start*4:(rs+rl)*4]).hexdigest();key=(il,rl,h)
   if key in wanted:matched[key]+=1;reasons.append('raw_safety_conversation')
  for p in pref:
   length=p['prefix_tokens']
   if il>=length and hashlib.sha256(span[start*4:(start+length)*4]).hexdigest()==p['prefix_sha256']:reasons.append('manual_conversation:'+p['sample_id'])
  if reasons:selected_idx.append(i);why.update(reasons)
 missing=[dict(inst_len=k[0],resp_len=k[1],sha256=k[2],raw_rows=owners[k]) for k in wanted.keys()-matched.keys()]
 write_json(out/'unmatched.json',missing)
 if missing:raise ValueError(f'{name}: {len(missing)} unmatched rendered target hashes; evidence in {out}')
 idx=np.array(selected_idx,dtype=np.uint64);out.mkdir(parents=True,exist_ok=True);np.save(out/'excluded_indices.npy',idx)
 # Verify mapped exclusions against the actual shared token backing, not just local reservoirs.
 global_tokens=np.load(Path(load(WORK/'policy.json')['base'])/'tokens.npy',mmap_mode='r');gspan=memoryview(global_tokens).cast('B')
 for i in selected_idx:
  start=int(a['inst_start'][i]);end=int(a['resp_start'][i]+a['resp_len'][i]);gs=start+entry['start'];ge=end+entry['start']
  assert hashlib.sha256(span[start*4:end*4]).digest()==hashlib.sha256(gspan[gs*4:ge*4]).digest()
 r=dict(name=name,entry_index=job['entry_index'],source_targets=n,excluded_targets=len(idx),excluded_raw_conversations=raw_count,raw_expanded_targets=sum(wanted.values()),raw_unique_target_hashes=len(wanted),unmatched_hashes=0,unrenderable_raw_targets=skipped,reasons=dict(why),indices_sha256=file_hash(out/'excluded_indices.npy'),global_backing_match_verified=True)
 write_json(receipt,r);return r

def mapping(workers):
 p=prepare();assert file_hash(MANIFEST)==p['manifest_sha256'];results=[]
 with ProcessPoolExecutor(max_workers=workers,initializer=initialize,initargs=(p['base'],)) as pool:
  tasks={pool.submit(map_job,j):j for j in p['jobs']}
  for f in as_completed(tasks):
   r=f.result();results.append(r);print('mapped',r['name'],r['excluded_targets'],flush=True)
 write_json(WORK/'mapping-summary.json',sorted(results,key=lambda r:r['entry_index']))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','map']);p.add_argument('--workers',type=int,default=32);args=p.parse_args()
 if args.phase=='prepare':prepare()
 else:mapping(args.workers)
