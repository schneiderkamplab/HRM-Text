"""Build ordinary per-source token arrays, with optional measured cache reuse."""
import argparse
from collections import Counter,OrderedDict,defaultdict
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
import fcntl
import gc
import importlib.metadata
import os
from pathlib import Path
import shutil
import time
import numpy as np
from tokenizers import Tokenizer
from prepare_daen_sources import load,save,sha
from tokenize_dfm15_daen import FIELDS,digest_file
from daen_language import screen

STATE={}
MEMORY_LIMIT=2_000_000_000_000

def memory_used():
    values={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()}
    return values['MemTotal']-values['MemAvailable']

def first_policy_match(coords,old,new):
    """Apply exact versioned replacements without changing unmatched rows."""
    if not len(old):return 0
    idx=np.searchsorted(old[:,0],coords[:,0]);safe=np.minimum(idx,len(old)-1)
    mask=(idx<len(old))&np.all(old[safe]==coords,axis=1)
    coords[mask]=new[safe[mask]]
    return int(mask.sum())

def cache_matches(index,coords,keys=None):
    if index is None or not len(index):return np.zeros(len(coords),bool),np.zeros(len(coords),dtype=np.int64)
    pos=np.searchsorted(index['key'] if keys is None else keys,coords[:,0]);safe=np.minimum(pos,len(index)-1)
    match=(pos<len(index))&(index['key'][safe]==coords[:,0])
    for field,col in [('ilen',1),('rstart',2),('rlen',3)]:match&=index[field][safe]==coords[:,col]
    return match,safe

def init(root,tokenizer,cache_enabled):
    os.environ['TOKENIZERS_PARALLELISM']='false'
    root=Path(root);m=load(root/'sources.json')
    legacy=Path(m['legacy_root']);contract=load(legacy/'tokenization-contract.json')
    from build_daen_mixture_tokenizer import ORIGINAL
    if sha(Path(tokenizer)/'tokenizer.json')!=contract['tokenizer_sha256']:raise ValueError('Cache tokenizer mismatch')
    if sha(Path(__file__).with_name('daen_language.py'))!=contract['code'][str(Path(__file__).with_name('daen_language.py').resolve())]:
        raise ValueError('Cache language policy code differs')
    maps=[]
    for path in m['conditioning_maps']:
        a=np.load(path);old,new=a['old'],a['new'];order=np.argsort(old[:,0]);maps.append((old[order],new[order]))
    STATE.update(root=root,manifest=m,new=Tokenizer.from_file(str(Path(tokenizer)/'tokenizer.json')),
        old=Tokenizer.from_file(str(ORIGINAL)),tokens=np.load(Path(m['backing'])/'tokens.npy',mmap_mode='r'),
        cache=None,cache_keys=None,catalog=[],cache_allowed=cache_enabled,legacy_contract_sha256=sha(legacy/'tokenization-contract.json'),
        lru=OrderedDict(),maps=maps,benchmarks=defaultdict(list))
    try_load_cache()

def try_load_cache():
    s=STATE;root=s['root'];ready=root/'cache/ready.json'
    if not s['cache_allowed'] or s['cache'] is not None or not ready.exists():return
    pin=load(ready)
    if pin['legacy_contract_sha256']!=s['legacy_contract_sha256'] or sha(root/'cache/shards.json')!=pin['catalog_sha256']:
        raise ValueError('Cache identity mismatch')
    # The builder hashes the complete index before atomically publishing ready.
    # Avoid 128 redundant multi-GB hashes in the worker hot path.
    # NumPy copies a strided record-field haystack for searchsorted. A dedicated
    # contiguous column avoids copying gigabytes for every 8192-row block.
    if not (root/'cache/keys-ready.json').exists():return
    key_pin=load(root/'cache/keys-ready.json')
    if key_pin['index_sha256']!=pin['index_sha256']:raise ValueError('Cache key column belongs to another index')
    s['cache']=np.load(root/'cache/index.npy',mmap_mode='r');s['cache_keys']=np.load(root/'cache/keys.npy',mmap_mode='r')
    if len(s['cache'])!=len(s['cache_keys']):raise ValueError('Cache key column length mismatch')
    s['catalog']=load(root/'cache/shards.json')

def memory_guard():
    if memory_used()<MEMORY_LIMIT*.90:return
    STATE['lru'].clear()
    import daen_language
    daen_language.DETECTOR=None;gc.collect()
    while memory_used()>MEMORY_LIMIT*.85:time.sleep(1)

def cached_bytes(record):
    shard=int(record['shard']);s=STATE
    if shard in s['lru']:
        tokens=s['lru'].pop(shard);s['lru'][shard]=tokens
    else:
        info=s['catalog'][shard];p=Path(info['path'])/'tokens.npy';stat=p.stat()
        if stat.st_size!=info['token_bytes'] or stat.st_mtime_ns!=info['token_mtime_ns']:
            raise ValueError('Verified cache token file changed: '+str(p))
        tokens=np.load(p,mmap_mode='r');s['lru'][shard]=tokens
        if len(s['lru'])>128:s['lru'].popitem(last=False)
    start,length=int(record['newstart']),int(record['newilen'])
    rstart,rlength=int(record['newrstart']),int(record['newrlen'])
    return tokens[start:start+length].astype('<u4',copy=False).tobytes(),tokens[rstart:rstart+rlength].astype('<u4',copy=False).tobytes()

def fresh_bytes(coords,entry):
    s=STATE;a,b,c,d=map(int,coords)
    prompt=s['old'].decode(s['tokens'][a:a+b].tolist(),skip_special_tokens=False)
    response=s['old'].decode(s['tokens'][c:c+d].tolist(),skip_special_tokens=False)
    accepted,reason,language=screen(prompt,response,entry)
    if not accepted:return None,reason
    encoded=[]
    for text in (prompt,response):
        ids=s['new'].encode(text,add_special_tokens=False).ids
        if s['new'].decode(ids,skip_special_tokens=False)!=text:raise ValueError('Retokenization is not lossless')
        encoded.append(np.asarray(ids,dtype='<u4').tobytes())
    if not encoded[1]:raise ValueError('Empty new response')
    return tuple(encoded),reason

def choose_bytes(coords,entry,record,counts):
    """Cold lookup + materialized copy is timed; slow cache bins are bypassed."""
    # Appended conditioning variants were previously admitted under a dedicated
    # English source policy. A mixed parent must re-run its own row decision;
    # cached token equality alone does not transfer that admission decision.
    if (record is not None and entry['decision']!='include'
            and not entry.get('start',0)<=int(coords[0])<entry.get('end',2**64)):
        counts['fresh_policy_boundary']+=1
        return fresh_bytes(coords,entry)
    if record is None:
        counts['fresh_misses']+=1;return fresh_bytes(coords,entry)
    counts['cache_matches']+=1
    length=int(coords[1]+coords[3]);bucket=next(b for b in [128,512,2048,2**63] if length<=b)
    key=(entry['decision'],entry['category'],bucket)
    measurements=STATE['benchmarks'][key]
    # Sample each bin and periodically recheck under the current I/O load.
    probe=len(measurements)<8 or counts['cache_matches']%1024==0
    use=bool(measurements) and np.median([v[0] for v in measurements[-16:]])<.90*np.median([v[1] for v in measurements[-16:]])
    if probe:
        t=time.perf_counter();cached=cached_bytes(record);cache_time=time.perf_counter()-t
        t=time.perf_counter();fresh,reason=fresh_bytes(coords,entry);fresh_time=time.perf_counter()-t
        if fresh is None or cached!=fresh:raise ValueError('Cache differs from fresh exact-boundary tokenization')
        measurements.append((cache_time,fresh_time));counts['benchmark_rows']+=1
        counts['fresh_benchmark']+=1
        return fresh,reason
    if use:
        t=time.perf_counter();result=cached_bytes(record);elapsed=time.perf_counter()-t
        counts['reused_rows']+=1
        # A latency spike immediately updates the decision for subsequent rows.
        if elapsed>2*np.median([v[1] for v in measurements[-16:]]):
            measurements.append((elapsed,np.median([v[1] for v in measurements[-16:]])))
        return result,'cached_accepted'
    counts['fresh_cache_bypass']+=1
    return fresh_bytes(coords,entry)

def source_work(entry):
    root=STATE['root'];target=root/'tokenized'/entry['name'];receipt=target/'complete.json'
    if receipt.exists():
        r=load(receipt)
        for f,pin in r['files'].items():
            if (target/f).stat().st_size!=pin['bytes'] or digest_file(target/f)!=pin['sha256']:
                raise ValueError('Completed source receipt integrity failure')
        return r
    memory_guard();try_load_cache();began=time.time();path=Path(entry['path'])
    a={k:np.load(path/(k+'.npy'),mmap_mode='r') for k in FIELDS};n=len(a['inst_start'])
    for k,stat in entry['index_stats'].items():
        p=path/(k+'.npy')
        if p.stat().st_size!=stat['bytes'] or p.stat().st_mtime_ns!=stat['mtime_ns']:raise ValueError('Source indices changed')
    for pin in entry['selection_pins']:
        if sha(pin['path'])!=pin['sha256']:raise ValueError('Source selection changed')
    selected=np.load(entry['selection_path'],mmap_mode='r') if entry.get('selection_path') else None
    valid=np.load(entry['valid_path'],mmap_mode='r') if entry.get('valid_path') else None
    stage=target.with_name(target.name+'.building')
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir(parents=True)
    # One compact per-source pool. No sampling cap or repeat is applied here.
    index={k:np.lib.format.open_memmap(stage/(k+'.building.npy'),mode='w+',dtype=np.uint64,shape=(n,)) for k in FIELDS}
    original=np.lib.format.open_memmap(stage/'source_rows.building.npy',mode='w+',dtype=np.uint64,shape=(n,))
    statuses=np.lib.format.open_memmap(stage/'selection_status.npy',mode='w+',dtype=np.uint8,shape=(n,));statuses[:]=0
    written=offset=long=0;counts=Counter();reasons=Counter();row_count=len(selected) if selected is not None else n
    with (stage/'tokens.raw').open('wb',buffering=4*1024*1024) as raw:
        for off in range(0,row_count,8192):
            memory_guard()
            rows=np.asarray(selected[off:off+8192]) if selected is not None else np.arange(off,min(off+8192,n))
            keep=a['resp_len'][rows]>0
            if valid is not None:keep&=valid[rows]>0
            statuses[rows[~keep]]=1;counts['empty_or_repair_quarantined']+=int((~keep).sum());rows=rows[keep]
            coords=np.column_stack([a[k][rows] for k in FIELDS]).astype(np.uint64)
            coords[:,0]+=entry['start'];coords[:,2]+=entry['start']
            for old,new in STATE['maps']:counts['conditioning_replacements']+=first_policy_match(coords,old,new)
            slow=(counts['cache_matches']>=1024 and counts['fresh_cache_bypass']>20*max(1,counts['reused_rows']))
            disabled=(root/'cache/disable').exists()
            if disabled or (slow and (off//8192)%32!=0):
                matches=np.zeros(len(coords),dtype=bool);positions=np.zeros(len(coords),dtype=np.int64)
                counts['cache_skipped_blocks']+=1
            else:
                t=time.perf_counter();matches,positions=cache_matches(STATE['cache'],coords,STATE.get('cache_keys'))
                counts['cache_lookup_microseconds']+=int((time.perf_counter()-t)*1e6)
            for i,row in enumerate(rows):
                record=STATE['cache'][positions[i]] if matches[i] else None
                result,reason=choose_bytes(coords[i],entry,record,counts);reasons[reason]+=1
                if result is None:statuses[row]=2;continue
                lengths=[len(v)//4 for v in result]
                if len(result[0])%4 or len(result[1])%4:raise ValueError('Invalid cache dtype')
                for field,blob,length in zip(('inst','resp'),result,lengths):
                    index[field+'_start'][written]=offset;index[field+'_len'][written]=length;raw.write(blob);offset+=length
                original[written]=row;written+=1;statuses[row]=3;long+=sum(lengths)>4097
            save(stage/'progress.json',dict(processed=min(off+8192,row_count),source_rows=n,kept=written,tokens=offset,
                counts=dict(counts),elapsed_seconds=time.time()-began))
    target_tokens=np.lib.format.open_memmap(stage/'tokens.npy',mode='w+',dtype=np.uint32,shape=(offset,))
    if offset:
        raw=np.memmap(stage/'tokens.raw',dtype=np.uint32,mode='r')
        for off in range(0,offset,2_000_000):target_tokens[off:off+2_000_000]=raw[off:off+2_000_000]
        del raw
    target_tokens.flush();del target_tokens;(stage/'tokens.raw').unlink()
    for k,v in index.items():
        np.save(stage/(k+'.npy'),v[:written]);v.flush()
    original.flush();np.save(stage/'source_rows.npy',original[:written]);statuses.flush()
    del index,original,statuses
    for p in stage.glob('*.building.npy'):p.unlink()
    save(stage/'metadata.json',dict(source=entry['name'],rows=written,tokens=offset,source_rows=n,
        over_4097=long,source_policy=entry['sampling_rule'],source_selection_applied=entry.get('selection_path'),
        raw_source_path=entry['path'],sampled=False,repeat_applied=False,
        status_codes={'0':'not_in_fixed_source_selection','1':'empty_or_repair_quarantined','2':'language_withheld','3':'retained'}))
    r=dict(name=entry['name'],source_rows=n,rows=written,tokens=offset,over_4097=long,counts=dict(counts),reasons=dict(reasons),
        cache_benchmarks={str(k):dict(probes=len(v),median_cache_seconds=float(np.median([x[0] for x in v[-16:]])),
            median_fresh_seconds=float(np.median([x[1] for x in v[-16:]]))) for k,v in STATE['benchmarks'].items()},
        elapsed_seconds=time.time()-began,files={p.name:dict(bytes=p.stat().st_size,sha256=digest_file(p)) for p in stage.iterdir()})
    save(stage/'complete.json',r);stage.rename(target);return r

def run(args):
    root=args.root;root.mkdir(parents=True,exist_ok=True)
    with (root/'run.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest=load(root/'sources.json');legacy=Path(manifest['legacy_root']);old=load(legacy/'tokenization-contract.json')
        if sha(args.tokenizer/'tokenizer.json')!=old['tokenizer_sha256']:raise ValueError('Different tokenizer from reusable work')
        # Index construction is optional. Never delay the source run indefinitely for it.
        cache_enabled=not args.no_cache
        if cache_enabled and (root/'cache/ready.json').exists():
            cache=load(root/'cache/ready.json')
            if cache['legacy_contract_sha256']!=sha(legacy/'tokenization-contract.json'):raise ValueError('Cache run identity changed')
            if sha(root/'cache/shards.json')!=cache['catalog_sha256'] or digest_file(root/'cache/index.npy')!=cache['index_sha256']:
                raise ValueError('Cache index integrity mismatch')
        workers=min(args.workers,max(1,int((MEMORY_LIMIT*.85-memory_used())//8_000_000_000)))
        contract=dict(source_manifest_sha256=sha(root/'sources.json'),tokenizer_sha256=sha(args.tokenizer/'tokenizer.json'),
            workers=workers,memory_limit_bytes=MEMORY_LIMIT,memory_pause_bytes=int(MEMORY_LIMIT*.9),
            cache_policy='use_when_ready_and_faster' if cache_enabled else 'disabled',
            code={str(p):sha(p) for p in [Path(__file__),Path(__file__).with_name('daen_language.py')]})
        pin=root/'contract.json'
        if pin.exists() and load(pin)!=contract:raise ValueError('Source-pool resume contract changed')
        save(pin,contract)
        info=load(legacy/'tokenized/tokenizer_info.json');save(root/'tokenized/tokenizer_info.json',info)
        began=time.time();totals=Counter();counts=Counter();reasons=Counter();next_job=completed=0;entries=manifest['entries'];peak=memory_used()
        with ProcessPoolExecutor(max_workers=workers,initializer=init,initargs=(str(root),str(args.tokenizer),cache_enabled)) as pool:
            pending={}
            while next_job<len(entries) or pending:
                used=memory_used();peak=max(peak,used)
                while next_job<len(entries) and len(pending)<workers and used<MEMORY_LIMIT*.85:
                    e=entries[next_job];pending[pool.submit(source_work,e)]=e['name'];next_job+=1
                if not pending:time.sleep(1);continue
                done,_=wait(pending,timeout=5,return_when=FIRST_COMPLETED)
                for f in done:
                    name=pending.pop(f)
                    try:r=f.result()
                    except Exception as exc:
                        for future in pending:future.cancel()
                        save(root/'progress.json',dict(status='failed',source=name,error=repr(exc)))
                        pool.shutdown(wait=False,cancel_futures=True);raise
                    completed+=1;totals.update({k:r[k] for k in ['source_rows','rows','tokens','over_4097']});counts.update(r['counts']);reasons.update(r['reasons'])
                save(root/'progress.json',dict(status='running',completed_sources=completed,total_sources=len(entries),active=len(pending),
                    workers=workers,totals=dict(totals),counts=dict(counts),reasons=dict(reasons),memory_used_bytes=used,
                    cache_index_ready=(root/'cache/ready.json').exists(),
                    peak_memory_used_bytes=peak,memory_limit_bytes=MEMORY_LIMIT,elapsed_seconds=time.time()-began))
                if done:print(completed,'/',len(entries),dict(totals),dict(counts),flush=True)
        save(root/'ready.json',dict(status='complete_reusable_tokenized_source_pool',totals=dict(totals),counts=dict(counts),
             reasons=dict(reasons),sources=len(entries),contract=contract,peak_memory_used_bytes=peak,elapsed_seconds=time.time()-began))

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--root',type=Path,default=Path('data/dfm15-daen/source-pool-v2'))
    p.add_argument('--tokenizer',type=Path,default=Path('data_io/trained_tokenizers/mimir_mini_dfm15_daen'))
    p.add_argument('--workers',type=int,default=128);p.add_argument('--no-cache',action='store_true');run(p.parse_args())
