"""Materialize stable epoch selections using verified known-evidence exclusions."""
from scripts.build_dfm15_helpful import *
CHUNK=2_000_000

def excluded(x, intervals, points):
 j=np.searchsorted(intervals[:,0],x,side='right')-1
 whole=(j>=0)&(x<intervals[np.maximum(j,0),1])
 k=np.searchsorted(points,x)
 partial=(k<len(points))&(points[np.minimum(k,len(points)-1)]==x) if len(points) else np.zeros(len(x),bool)
 return whole|partial

def epoch(e,base,stage,intervals,points):
 src=base/f'epoch_{e}';dst=stage/f'epoch_{e}';dst.mkdir(exist_ok=True)
 a={k:np.load(src/f'{k}.npy',mmap_mode='r') for k in FIELDS};n=len(a['inst_start'])
 if (dst/'receipt.json').exists():
  r=load(dst/'receipt.json')
  assert all(file_hash(dst/k)==v for k,v in r['sha256'].items());return r
 counts=Counter()
 for lo in range(0,n,CHUNK):
  hi=min(n,lo+CHUNK);keep=~excluded(a['inst_start'][lo:hi],intervals,points);length=a['inst_len'][lo:hi]+a['resp_len'][lo:hi]
  counts['parent_rows']+=hi-lo;counts['rows']+=int(keep.sum());counts['parent_tokens']+=int(length.sum());counts['tokens']+=int(length[keep].sum());counts['response_tokens']+=int(a['resp_len'][lo:hi][keep].sum())
 assert counts['parent_tokens']==[134516630734,134515708238,134516078539][e]
 fields=list(FIELDS)
 if (src/'category_id.npy').exists():fields.append('category_id');a['category_id']=np.load(src/'category_id.npy',mmap_mode='r')
 out={k:np.lib.format.open_memmap(dst/f'{k}.npy',mode='w+',dtype=a[k].dtype,shape=(counts['rows'],)) for k in fields}
 parents=np.lib.format.open_memmap(dst/'parent_row.npy',mode='w+',dtype=np.uint64,shape=(counts['rows'],))
 adds=np.load(src/'addition_positions.npy',mmap_mode='r');newadds=[];pos=0
 for lo in range(0,n,CHUNK):
  hi=min(n,lo+CHUNK);ix=np.flatnonzero(~excluded(a['inst_start'][lo:hi],intervals,points))+lo;end=pos+len(ix)
  for k in fields:out[k][pos:end]=a[k][ix]
  parents[pos:end]=ix
  selected=adds[(adds>=lo)&(adds<hi)];j=np.searchsorted(ix,selected)
  if len(ix):valid=(j<len(ix))&(ix[np.minimum(j,len(ix)-1)]==selected);newadds.append(j[valid]+pos)
  pos=end
 assert pos==counts['rows']
 for v in out.values():v.flush()
 parents.flush();np.save(dst/'addition_positions.npy',np.concatenate(newadds).astype(np.int64))
 # Exhaustive independent stable-subsequence and field identity verification.
 pos=0
 for lo in range(0,n,CHUNK):
  hi=min(n,lo+CHUNK);expected=np.flatnonzero(~excluded(a['inst_start'][lo:hi],intervals,points))+lo;end=pos+len(expected)
  assert np.array_equal(parents[pos:end],expected)
  for k in fields:assert np.array_equal(out[k][pos:end],a[k][expected])
  pos=end
 counts['removed_rows']=n-counts['rows'];counts['removed_tokens']=counts['parent_tokens']-counts['tokens'];counts['autoregressive_tokens']=counts['tokens']-counts['rows']
 r=dict(epoch=e,**counts,verified_exact_stable_subsequence=True,sha256={p.name:file_hash(p) for p in sorted(dst.glob('*.npy'))})
 write_json(dst/'receipt.json',r);print(json.dumps(r),flush=True);return r

def main():
 p=prepare();assert file_hash(MANIFEST)==p['manifest_sha256'];assert file_hash(TOKENIZER)==p['tokenizer_sha256']
 m=load(MANIFEST);whole=[e for e in m['entries'] if e['name'] in p['whole_sources']];assert set(e['name'] for e in whole)==set(p['whole_sources'])
 intervals=np.array(sorted((e['start'],e['end']) for e in whole),dtype=np.uint64);assert np.all(intervals[1:,0]>=intervals[:-1,1])
 r=load(WORK/'mapping-summary.json');assert len(r)==len(p['jobs']);points=[]
 for v in r:
  d=WORK/'mapping'/str(v['entry_index']);assert not v['unmatched_hashes'];assert file_hash(d/'excluded_indices.npy')==v['indices_sha256']
  e=m['entries'][v['entry_index']];idx=np.load(d/'excluded_indices.npy');local=np.load(Path(e['path'])/'inst_start.npy',mmap_mode='r');points.append(local[idx]+e['start'])
 points=np.unique(np.concatenate(points));np.save(WORK/'excluded_global_inst_start.npy',points);np.save(WORK/'excluded_source_intervals.npy',intervals)
 base=Path(p['base']);stage=OUT.with_name(OUT.name+'.building');assert not OUT.exists();stage.mkdir(exist_ok=True)
 if not (stage/'tokens.npy').exists():(stage/'tokens.npy').symlink_to(base/'tokens.npy')
 shutil.copyfile(base/'chat_template.jinja',stage/'chat_template.jinja')
 with ProcessPoolExecutor(max_workers=3) as pool:results=list(pool.map(epoch,range(3),[base]*3,[stage]*3,[intervals]*3,[points]*3))
 meta=load(base/'metadata.json');meta['total_length']=round(sum(r['tokens'] for r in results)/3);meta['tokenizer_info'].update(tokenizer_path=str(TOKENIZER),chat_template_path=str(OUT/'chat_template.jinja'));meta['helpful_policy']=str(WORK/'policy.json');write_json(stage/'metadata.json',meta)
 receipt=dict(base=str(base),tokenizer_path=str(TOKENIZER),tokenizer_sha256=p['tokenizer_sha256'],vocab_size=262144,whole_sources=len(p['whole_sources']),mapped_partial_targets=len(points),policy_sha256=file_hash(WORK/'policy.json'),epochs=results,shared_immutable_backing=True,scope='Known evidenced exclusions; not a certification of no remaining refusal/safety data',script_sha256=file_hash(Path(__file__)))
 write_json(stage/'validated.json',receipt);write_json(stage/'ready.json',dict(status='ready',validated_sha256=file_hash(stage/'validated.json')));stage.rename(OUT);write_json(WORK/'build-receipt.json',receipt)
if __name__=='__main__':main()
