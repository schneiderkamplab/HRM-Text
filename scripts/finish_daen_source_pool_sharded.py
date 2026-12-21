"""Finish source pools with bounded row shards and ordered per-source merges.

No epoch cache. Durable prefixes from interrupted source jobs are resumed only
through complete token boundaries. Original source identities/caps stay intact.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,wait,FIRST_COMPLETED
import fcntl
import os
from pathlib import Path
import shutil
import time
import numpy as np
from prepare_daen_sources import load,save,sha
from tokenize_dfm15_daen import FIELDS,digest_file
import tokenize_daen_source_pool as engine

def pins(folder):
    return {p.name:dict(bytes=p.stat().st_size,sha256=digest_file(p)) for p in folder.iterdir() if p.is_file() and p.name!='complete.json'}

def verify(folder):
    r=load(folder/'complete.json')
    for name,pin in r['files'].items():
        p=folder/name
        if p.stat().st_size!=pin['bytes'] or digest_file(p)!=pin['sha256']:raise ValueError('Shard integrity mismatch: '+str(p))
    return r

def copy_raw(raw_path,target,count):
    dest=np.lib.format.open_memmap(target,mode='w+',dtype=np.uint32,shape=(count,))
    if count:
        source=np.memmap(raw_path,mode='r',dtype=np.uint32,shape=(count,))
        for i in range(0,count,2_000_000):dest[i:i+2_000_000]=source[i:i+2_000_000]
        del source
    dest.flush();del dest

def recover_prefix(partial,entry,destination):
    """Return the next original source row, never trust unflushed token bytes."""
    receipt=destination/'complete.json'
    if receipt.exists():return verify(destination)
    progress=load(partial/'progress.json');k=progress['kept'];n=entry['source_rows']
    a={key:np.load(partial/(key+'.building.npy'),mmap_mode='r')[:k] for key in FIELDS}
    rows=np.load(partial/'source_rows.building.npy',mmap_mode='r')[:k]
    status=np.load(partial/'selection_status.npy',mmap_mode='r')
    ends=a['resp_start']+a['resp_len']
    if (np.any(ends[1:]<ends[:-1]) or np.any(a['resp_start']!=a['inst_start']+a['inst_len'])
            or (k and a['inst_start'][0]!=0) or np.any(a['inst_start'][1:]!=ends[:-1])):
        raise ValueError('Non-contiguous interrupted output')
    safe=int(np.searchsorted(ends,(partial/'tokens.raw').stat().st_size//4,side='right'))
    selected=np.load(entry['selection_path'],mmap_mode='r') if entry.get('selection_path') else None
    processed=progress['processed']
    committed_end=int(selected[processed]) if selected is not None and processed<len(selected) else (n if selected is not None else processed)
    stop=int(rows[safe]) if safe<k else committed_end
    count=int(ends[safe-1]) if safe else 0
    if (np.count_nonzero(status[:stop]==3)!=safe or np.any(status[rows[:safe]]!=3)
            or (safe and (rows[safe-1]>=stop or np.any(rows[1:safe]<=rows[:safe-1])))):
        raise ValueError('Interrupted source/status prefix differs')
    stage=destination.with_name(destination.name+'.building');stage.mkdir(parents=True,exist_ok=True)
    copy_raw(partial/'tokens.raw',stage/'tokens.npy',count)
    for key,v in a.items():np.save(stage/(key+'.npy'),v[:safe])
    np.save(stage/'source_rows.npy',rows[:safe]);np.save(stage/'selection_status.npy',status[:stop])
    reasons=dict(preserved_prefix_accepted=safe,preserved_prefix_language_withheld=int(np.count_nonzero(status[:stop]==2)))
    r=dict(start=0,end=stop,rows=safe,tokens=count,source_rows=n,
        over_4097=int(np.count_nonzero(a['inst_len'][:safe]+a['resp_len'][:safe]>4097)),
        counts=dict(resumed_prefix_rows=safe,rolled_back_retained_rows=k-safe),reasons=reasons,
        elapsed_seconds=progress['elapsed_seconds'],files=pins(stage))
    save(stage/'complete.json',r);stage.rename(destination);return r

def prepare(root,chunk_rows):
    work=root/'sharded-work';plan_path=work/'plan.json'
    if plan_path.exists():return load(plan_path)
    manifest=load(root/'sources.json');entries=[]
    for e in manifest['entries']:
        if not (root/'tokenized'/e['name']/'complete.json').exists():entries.append(e)
    work.mkdir(parents=True,exist_ok=True)
    def recover(e):
        old=root/'tokenized'/(e['name']+'.building');archive=work/'original-partials'/e['name']
        archive.parent.mkdir(parents=True,exist_ok=True)
        if old.exists():old.rename(archive)
        folder=work/'chunks'/e['name'];folder.mkdir(parents=True,exist_ok=True)
        result=recover_prefix(archive,e,folder/'prefix') if archive.exists() else None
        return e,result
    recovered=[]
    with ThreadPoolExecutor(max_workers=8) as pool:recovered=list(pool.map(recover,entries))
    sources=[];jobs=[]
    for e,r in recovered:
        start=r['end'] if r else 0;pieces=[str(work/'chunks'/e['name']/'prefix')] if r else []
        seconds_per_row=r['elapsed_seconds']/max(1,start) if r else 1
        for lo in range(start,e['source_rows'],chunk_rows):
            hi=min(lo+chunk_rows,e['source_rows']);path=work/'chunks'/e['name']/f'rows-{lo:012d}-{hi:012d}'
            pieces.append(str(path));jobs.append(dict(entry=e,start=lo,end=hi,path=str(path),estimated_seconds=(hi-lo)*seconds_per_row))
        sources.append(dict(entry=e,pieces=pieces,preserved_until=start))
    jobs.sort(key=lambda j:-j['estimated_seconds'])
    plan=dict(schema='daen-source-row-shards-v1',sources=sources,jobs=jobs,chunk_rows=chunk_rows,
        remaining_rows=sum(j['end']-j['start'] for j in jobs),preserved_rows=sum(s['preserved_until'] for s in sources),
        source_manifest_sha256=sha(root/'sources.json'))
    save(plan_path,plan);print('Plan:',len(sources),'sources',len(jobs),'shards',plan['remaining_rows'],'remaining rows',flush=True)
    return plan

def work_shard(job):
    entry=job['entry'];lo,hi=job['start'],job['end'];target=Path(job['path'])
    if (target/'complete.json').exists():return verify(target)
    engine.memory_guard();began=time.time();p=Path(entry['path'])
    a={k:np.load(p/(k+'.npy'),mmap_mode='r') for k in FIELDS}
    selected=np.load(entry['selection_path'],mmap_mode='r') if entry.get('selection_path') else None
    valid=np.load(entry['valid_path'],mmap_mode='r') if entry.get('valid_path') else None
    if selected is None:rows=np.arange(lo,hi,dtype=np.uint64)
    else:rows=selected[np.searchsorted(selected,lo):np.searchsorted(selected,hi)]
    status=np.zeros(hi-lo,dtype=np.uint8);keep=a['resp_len'][rows]>0
    if valid is not None:keep&=valid[rows]>0
    status[rows[~keep]-lo]=1;rows=rows[keep]
    coords=np.column_stack([a[k][rows] for k in FIELDS]).astype(np.uint64);coords[:,0]+=entry['start'];coords[:,2]+=entry['start']
    counts=Counter(empty_or_repair_quarantined=int((~keep).sum()));reasons=Counter()
    for old,new in engine.STATE['maps']:counts['conditioning_replacements']+=engine.first_policy_match(coords,old,new)
    stage=target.with_name(target.name+'.building')
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir(parents=True)
    arrays={k:[] for k in FIELDS};original=[];offset=long=0
    with (stage/'tokens.raw').open('wb',buffering=4*1024*1024) as raw:
        for i,row in enumerate(rows):
            if i%1024==0:engine.memory_guard()
            value,reason=engine.fresh_bytes(coords[i],entry);reasons[reason]+=1;counts['fresh_rows']+=1
            if value is None:status[row-lo]=2;continue
            lengths=[len(b)//4 for b in value]
            for field,blob,length in zip(('inst','resp'),value,lengths):
                arrays[field+'_start'].append(offset);arrays[field+'_len'].append(length);raw.write(blob);offset+=length
            original.append(int(row));status[row-lo]=3;long+=sum(lengths)>4097
    copy_raw(stage/'tokens.raw',stage/'tokens.npy',offset);(stage/'tokens.raw').unlink()
    for k,v in arrays.items():np.save(stage/(k+'.npy'),np.asarray(v,dtype=np.uint64))
    np.save(stage/'source_rows.npy',np.asarray(original,dtype=np.uint64));np.save(stage/'selection_status.npy',status)
    r=dict(start=lo,end=hi,rows=len(original),tokens=offset,source_rows=entry['source_rows'],over_4097=long,
        counts=dict(counts),reasons=dict(reasons),elapsed_seconds=time.time()-began,files=pins(stage))
    save(stage/'complete.json',r);target.parent.mkdir(parents=True,exist_ok=True);stage.rename(target);return r

def merge_source(root,source):
    e=source['entry'];target=root/'tokenized'/e['name']
    if (target/'complete.json').exists():return verify(target)
    pieces=[Path(p) for p in source['pieces']];reports=[verify(p) for p in pieces]
    previous=0
    for r in reports:
        if r['start']!=previous:raise ValueError('Overlapping or missing shard interval')
        previous=r['end']
    if previous!=e['source_rows']:raise ValueError('Incomplete source coverage')
    rows=sum(r['rows'] for r in reports);tokens=sum(r['tokens'] for r in reports)
    stage=root/'sharded-work/merge'/e['name']
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir(parents=True)
    out=np.lib.format.open_memmap(stage/'tokens.npy',mode='w+',dtype=np.uint32,shape=(tokens,))
    indices={k:np.lib.format.open_memmap(stage/(k+'.npy'),mode='w+',dtype=np.uint64,shape=(rows,)) for k in FIELDS}
    originals=np.lib.format.open_memmap(stage/'source_rows.npy',mode='w+',dtype=np.uint64,shape=(rows,))
    statuses=np.lib.format.open_memmap(stage/'selection_status.npy',mode='w+',dtype=np.uint8,shape=(e['source_rows'],))
    offset=ordinal=0;counts=Counter();reasons=Counter()
    for p,r in zip(pieces,reports):
        a=np.load(p/'tokens.npy',mmap_mode='r')
        for i in range(0,len(a),2_000_000):out[offset+i:offset+min(i+2_000_000,len(a))]=a[i:i+2_000_000]
        for k in FIELDS:
            v=np.load(p/(k+'.npy'),mmap_mode='r');indices[k][ordinal:ordinal+len(v)]=v+(offset if k.endswith('_start') else 0)
        originals[ordinal:ordinal+r['rows']]=np.load(p/'source_rows.npy',mmap_mode='r')
        statuses[r['start']:r['end']]=np.load(p/'selection_status.npy',mmap_mode='r')
        offset+=r['tokens'];ordinal+=r['rows'];counts.update(r['counts']);reasons.update(r['reasons'])
    for a in [out,originals,statuses,*indices.values()]:a.flush()
    if (rows and (indices['inst_start'][0]!=0 or np.any(indices['resp_start']!=indices['inst_start']+indices['inst_len'])
          or np.any(indices['inst_start'][1:]!=indices['resp_start'][:-1]+indices['resp_len'][:-1])
          or indices['resp_start'][-1]+indices['resp_len'][-1]!=tokens or np.any(originals[1:]<=originals[:-1]))):
        raise ValueError('Merged token/source indices are not contiguous and ordered')
    if np.count_nonzero(statuses==3)!=rows:raise ValueError('Selection status accounting mismatch')
    del out,originals,statuses,indices
    long=sum(r['over_4097'] for r in reports)
    save(stage/'metadata.json',dict(source=e['name'],rows=rows,tokens=tokens,source_rows=e['source_rows'],over_4097=long,
        source_policy=e['sampling_rule'],source_selection_applied=e.get('selection_path'),raw_source_path=e['path'],
        sampled=False,repeat_applied=False,sharded=True,
        status_codes={'0':'not_in_fixed_source_selection','1':'empty_or_repair_quarantined','2':'language_withheld','3':'retained'}))
    r=dict(name=e['name'],source_rows=e['source_rows'],rows=rows,tokens=tokens,over_4097=long,
        counts=dict(counts),reasons=dict(reasons),sharded=True,files=pins(stage))
    save(stage/'complete.json',r);target.parent.mkdir(parents=True,exist_ok=True);stage.rename(target);return r

def run(args):
    root=args.root
    with (root/'run.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plan=prepare(root,args.chunk_rows)
        contract=dict(manifest_sha256=sha(root/'sources.json'),tokenizer_sha256=sha(args.tokenizer/'tokenizer.json'),
            plan_sha256=sha(root/'sharded-work/plan.json'),workers=args.workers,cache_policy='disabled',
            code={str(p):sha(p) for p in [Path(__file__),Path(engine.__file__),Path(engine.__file__).with_name('daen_language.py')]})
        pin=root/'sharded-work/contract.json'
        if pin.exists() and load(pin)!=contract:raise ValueError('Sharded resume contract changed')
        save(pin,contract);jobs=plan['jobs'];began=time.time();completed=next_job=done_rows=0
        with ProcessPoolExecutor(max_workers=args.workers,initializer=engine.init,initargs=(str(root),str(args.tokenizer),False)) as pool:
            pending={}
            while next_job<len(jobs) or pending:
                used=engine.memory_used()
                while next_job<len(jobs) and len(pending)<args.workers and used<engine.MEMORY_LIMIT*.85:
                    job=jobs[next_job];pending[pool.submit(work_shard,job)]=job;next_job+=1
                if not pending:time.sleep(1);continue
                done,_=wait(pending,timeout=5,return_when=FIRST_COMPLETED)
                for f in done:
                    j=pending.pop(f)
                    try:r=f.result()
                    except Exception as exc:
                        for future in pending:future.cancel()
                        save(root/'progress.json',dict(status='failed',phase='sharded_tokenization',source=j['entry']['name'],error=repr(exc)))
                        pool.shutdown(wait=False,cancel_futures=True);raise
                    completed+=1;done_rows+=j['end']-j['start']
                save(root/'progress.json',dict(status='running',phase='sharded_tokenization',workers=args.workers,active=len(pending),
                    completed_shards=completed,total_shards=len(jobs),processed_tail_rows=done_rows,total_tail_rows=plan['remaining_rows'],
                    preserved_prefix_rows=plan['preserved_rows'],memory_used_bytes=used,memory_limit_bytes=engine.MEMORY_LIMIT,
                    elapsed_seconds=time.time()-began))
                if done:print('Shards',completed,'/',len(jobs),'rows',done_rows,flush=True)
        save(root/'progress.json',dict(status='running',phase='merging_sources',sources=len(plan['sources'])))
        with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(lambda s:merge_source(root,s),plan['sources']))
        manifest=load(root/'sources.json');totals=Counter();counts=Counter();reasons=Counter()
        for e in manifest['entries']:
            r=load(root/'tokenized'/e['name']/'complete.json')
            totals.update({k:r[k] for k in ['source_rows','rows','tokens','over_4097']});counts.update(r['counts']);reasons.update(r['reasons'])
        result=dict(status='complete_reusable_tokenized_source_pool',sources=len(manifest['entries']),totals=dict(totals),counts=dict(counts),
            reasons=dict(reasons),contract=load(root/'contract.json'),sharded_finish_contract=contract,elapsed_finish_seconds=time.time()-began)
        save(root/'ready.json',result);save(root/'progress.json',dict(status='complete',totals=dict(totals),sources=len(manifest['entries'])))
        print('COMPLETE',dict(totals),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--root',type=Path,default=Path('data/dfm15-daen/source-pool-v2'))
    p.add_argument('--tokenizer',type=Path,default=Path('data_io/trained_tokenizers/mimir_mini_dfm15_daen'))
    p.add_argument('--workers',type=int,default=128);p.add_argument('--chunk-rows',type=int,default=8192);run(p.parse_args())
