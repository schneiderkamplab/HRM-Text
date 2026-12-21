"""Index verified completed epoch shards by original supervision boundaries.

Only the first cached occurrence of an instruction pointer is indexed. Every
lookup must also match all three remaining original boundary fields; a mismatch
is a cache miss, never permission to reuse a truncated target.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from pathlib import Path
import time
import numpy as np
from prepare_daen_sources import load,save,sha
from tokenize_dfm15_daen import digest_file,FIELDS

CACHE_DTYPE=np.dtype([('key','<u8'),('ilen','<u4'),('rstart','<u8'),('rlen','<u4'),
    ('shard','<u4'),('newstart','<u8'),('newilen','<u4'),('newrstart','<u8'),('newrlen','<u4')])

def index(legacy,out,threads=32):
    if (out/'ready.json').exists():return load(out/'ready.json')
    out.mkdir(parents=True,exist_ok=True);began=time.time()
    manifest=load(legacy/'sources.json');base=Path(manifest['sampled']['15'])
    tasks=[];offset=0
    for epoch in range(3):
        folder=legacy/f'tokenized/epoch_{epoch}'
        for p in sorted(folder.iterdir()) if folder.exists() else []:
            if p.name.endswith('.building') or not p.is_dir():continue
            receipt=p/'complete.json'
            if not receipt.exists():continue
            r=load(receipt);tasks.append(dict(path=str(p.resolve()),epoch=epoch,offset=offset,rows=r['rows'],receipt=r));offset+=r['rows']
    if not tasks:raise ValueError('No completed cache shards')
    # A 2-TB budget is comfortably above this bounded index working set.
    if offset*100>400_000_000_000:raise ValueError('Cache index exceeds reserved 400-GB workspace')
    records=np.lib.format.open_memmap(out/'records.building.npy',mode='w+',dtype=CACHE_DTYPE,shape=(offset,))
    epochs={e:{k:np.load(base/f'epoch_{e}'/(k+'.npy'),mmap_mode='r') for k in FIELDS} for e in range(3)}
    def read(task_id):
        task=tasks[task_id];p=Path(task['path']);r=task['receipt']
        for name,pin in r['files'].items():
            if (p/name).stat().st_size!=pin['bytes'] or digest_file(p/name)!=pin['sha256']:
                raise ValueError('Cache integrity mismatch: '+str(p/name))
        rows=np.load(p/'original_epoch_rows.npy');n=len(rows)
        if n!=task['rows']:raise ValueError('Cache row count mismatch')
        values=np.empty(n,dtype=CACHE_DTYPE);a=epochs[task['epoch']]
        for field,original in zip(['key','ilen','rstart','rlen'],FIELDS):values[field]=a[original][rows]
        values['shard']=task_id
        for field,original in zip(['newstart','newilen','newrstart','newrlen'],FIELDS):values[field]=np.load(p/(original+'.npy'))
        records[task['offset']:task['offset']+n]=values
        token=p/'tokens.npy'
        return dict(path=str(p),epoch=task['epoch'],rows=n,token_bytes=token.stat().st_size,
                    token_mtime_ns=token.stat().st_mtime_ns,receipt_sha256=sha(p/'complete.json'))
    catalog=[None]*len(tasks);completed=0;next_id=0
    with ThreadPoolExecutor(max_workers=threads) as pool:
        pending={}
        while next_id<len(tasks) or pending:
            while next_id<len(tasks) and len(pending)<threads*2:
                pending[pool.submit(read,next_id)]=next_id;next_id+=1
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:catalog[pending.pop(f)]=f.result();completed+=1
            if completed%100<threads:
                save(out/'progress.json',dict(phase='verify_and_index',completed_shards=completed,total_shards=len(tasks),elapsed_seconds=time.time()-began))
    records.flush();save(out/'shards.json',catalog)
    save(out/'progress.json',dict(phase='deduplicate_pointer_index',occurrences=offset,elapsed_seconds=time.time()-began))
    starts=np.array(records['key']);order=np.argsort(starts,kind='stable');sorted_keys=starts[order]
    unique=np.empty(len(order),dtype=bool);unique[0]=True;unique[1:]=sorted_keys[1:]!=sorted_keys[:-1]
    chosen=order[unique];del order,unique,sorted_keys,starts
    target=np.lib.format.open_memmap(out/'index.building.npy',mode='w+',dtype=CACHE_DTYPE,shape=(len(chosen),))
    for i in range(0,len(chosen),1_000_000):target[i:i+1_000_000]=records[chosen[i:i+1_000_000]]
    target.flush();del target,records
    (out/'index.building.npy').rename(out/'index.npy')
    index=np.load(out/'index.npy',mmap_mode='r')
    keys=np.lib.format.open_memmap(out/'keys.building.npy',mode='w+',dtype=np.uint64,shape=(len(index),))
    for i in range(0,len(index),1_000_000):keys[i:i+1_000_000]=index['key'][i:i+1_000_000]
    keys.flush();del keys,index;(out/'keys.building.npy').rename(out/'keys.npy')
    # This temporary pointer table contains no token payload and is reproducible.
    (out/'records.building.npy').unlink()
    result=dict(status='verified_cache_index_ready',occurrences=offset,unique_pointers=len(chosen),shards=len(tasks),
        elapsed_seconds=time.time()-began,legacy_contract_sha256=sha(legacy/'tokenization-contract.json'),
        catalog_sha256=sha(out/'shards.json'),index_sha256=digest_file(out/'index.npy'),
        key_policy='Instruction start plus mandatory exact instruction length, response start and response length checks')
    save(out/'keys-ready.json',dict(index_sha256=result['index_sha256'],keys_sha256=digest_file(out/'keys.npy')))
    save(out/'ready.json',result);print(result,flush=True);return result

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--legacy',type=Path,default=Path('data/dfm15-daen/v1'))
    p.add_argument('--output',type=Path,default=Path('data/dfm15-daen/source-pool-v2/cache'));p.add_argument('--threads',type=int,default=32)
    a=p.parse_args();index(a.legacy,a.output,a.threads)
