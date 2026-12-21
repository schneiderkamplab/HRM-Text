"""Retokenize the frozen final DFM15 DA/EN selection with resumable CPU workers.

Decode/encode rendered instruction and response independently, preserving the
supervision boundary, native tools, reasoning, and later formatting repairs.
No truncation, sampling, upload, or training configuration mutation.
"""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
import importlib.metadata
import numpy as np
from tokenizers import Tokenizer
from prepare_daen_sources import load,save,sha
from daen_language import screen

FIELDS=('inst_start','inst_len','resp_start','resp_len')
STATE={}

def init(root,tokenizer,epoch):
    os.environ['TOKENIZERS_PARALLELISM']='false'
    m=load(Path(root)/'sources.json');base=Path(m['sampled']['15'])
    from build_daen_mixture_tokenizer import ORIGINAL
    STATE.update(root=Path(root),new=Tokenizer.from_file(str(Path(tokenizer)/'tokenizer.json')),
        old=Tokenizer.from_file(str(ORIGINAL)),entries=m['entries'],
        ends=np.array([e['end'] for e in m['entries']],dtype=np.uint64),
        tokens=np.load(base/'tokens.npy',mmap_mode='r'),
        arrays={k:np.load(base/f'epoch_{epoch}'/(k+'.npy'),mmap_mode='r') for k in FIELDS},epoch=epoch)

def digest_file(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def work(job):
    start,end=job; s=STATE;epoch=s['epoch'];name=f'part-{start:012d}-{end:012d}'
    target=s['root']/'tokenized'/f'epoch_{epoch}'/name
    receipt=target/'complete.json'
    if receipt.exists():
        r=load(receipt)
        for k,pin in r['files'].items():
            p=target/k
            if not p.exists() or p.stat().st_size!=pin['bytes'] or digest_file(p)!=pin['sha256']:
                raise ValueError('Completed shard integrity failure: '+str(p))
        return r
    stage=target.with_name(name+'.building')
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir(parents=True)
    arrays={k:v[start:end] for k,v in s['arrays'].items()}; n=end-start
    ids=np.searchsorted(s['ends'],arrays['inst_start'],side='right')
    if np.any(ids>=len(s['entries'])):raise ValueError('Unmapped original row')
    values={k:[] for k in FIELDS};original=[];sources=[];reasons=Counter();by_source=defaultdict(Counter)
    statuses=np.zeros(n,dtype=np.uint8);offset=0;long=0;maxlen=0
    with (stage/'tokens.raw').open('wb') as raw:
        for j,index in enumerate(ids):
            e=s['entries'][int(index)]; stat=by_source[e['name']];stat['seen']+=1
            if e['decision']=='exclude':
                reasons['source_excluded']+=1;statuses[j]=1;continue
            texts=[]
            for field in ('inst','resp'):
                pos,length=int(arrays[field+'_start'][j]),int(arrays[field+'_len'][j])
                if pos<e['start'] or pos+length>e['end']:raise ValueError('Row crosses source boundary')
                texts.append(s['old'].decode(s['tokens'][pos:pos+length].tolist(),skip_special_tokens=False))
            ok,reason,language=screen(*texts,e);reasons[reason]+=1
            if not ok:
                statuses[j]=2;stat['withheld']+=1;continue
            encoded=[s['new'].encode(t,add_special_tokens=False).ids for t in texts]
            for text,ids_new in zip(texts,encoded):
                if s['new'].decode(ids_new,skip_special_tokens=False)!=text:raise ValueError('Lossy retokenization')
            if not encoded[1]:raise ValueError('Empty target')
            length=sum(map(len,encoded));long+=length>4097;maxlen=max(maxlen,length)
            for field,ids_new in zip(('inst','resp'),encoded):
                values[field+'_start'].append(offset);values[field+'_len'].append(len(ids_new))
                np.asarray(ids_new,dtype=np.uint32).tofile(raw);offset+=len(ids_new)
            original.append(start+j);sources.append(int(index));statuses[j]=3;stat['kept']+=1;stat['tokens']+=length
    out=np.lib.format.open_memmap(stage/'tokens.npy',mode='w+',dtype=np.uint32,shape=(offset,))
    if offset:
        raw=np.memmap(stage/'tokens.raw',dtype=np.uint32,mode='r')
        for i in range(0,offset,2_000_000):out[i:i+2_000_000]=raw[i:i+2_000_000]
        del raw
    out.flush();del out;(stage/'tokens.raw').unlink()
    for k,v in values.items():np.save(stage/(k+'.npy'),np.asarray(v,dtype=np.uint64))
    np.save(stage/'original_epoch_rows.npy',np.asarray(original,dtype=np.uint64))
    np.save(stage/'source_ids.npy',np.asarray(sources,dtype=np.uint32))
    np.save(stage/'selection_status.npy',statuses)
    save(stage/'metadata.json',dict(rows=len(original),tokens=offset,max_seq_len=maxlen,over_4097=long,
        original_epoch=epoch,original_start=start,original_end=end,status_codes={'1':'source_excluded','2':'row_withheld','3':'included'},
        length_policy='preserve_without_truncation',supervision='original_instruction_response_boundary'))
    r=dict(epoch=epoch,start=start,end=end,rows=len(original),tokens=offset,over_4097=long,max_seq_len=maxlen,
        reasons=dict(reasons),sources={k:dict(v) for k,v in by_source.items()},
        files={p.name:dict(bytes=p.stat().st_size,sha256=digest_file(p)) for p in stage.iterdir()})
    save(stage/'complete.json',r);stage.rename(target)
    return r

def run(args):
    args.root.mkdir(parents=True,exist_ok=True)
    with (args.root/'tokenize.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest=load(args.root/'sources.json');base=Path(manifest['sampled']['15'])
        from build_daen_mixture_tokenizer import ORIGINAL
        canonical=Path(__file__).resolve().parents[2]/'brainsurgery/models/gemma4_31b/tokenizer.json'
        old,reference=load(ORIGINAL),load(canonical)
        if old['model']['vocab']!=reference['model']['vocab'] or old['decoder']!=reference['decoder']:
            raise ValueError('Original token-store decoder differs from export decoder')
        inputs=[base/'tokens.npy']+[base/f'epoch_{e}'/(k+'.npy') for e in args.epochs for k in FIELDS]
        contract=dict(manifest_sha256=sha(args.root/'sources.json'),tokenizer_sha256=sha(args.tokenizer/'tokenizer.json'),
            sample_metadata_sha256=sha(base/'metadata.json'),workers=args.workers,epochs=args.epochs,chunk_rows=args.chunk_rows,
            input_arrays={str(p):dict(bytes=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns) for p in inputs},
            original_tokenizer_sha256=sha(ORIGINAL),template_sha256=sha(args.tokenizer/'chat_template.jinja'),
            dependencies={k:importlib.metadata.version(k) for k in ['numpy','tokenizers','lingua-language-detector']},
            code={str(p):sha(p) for p in [Path(__file__),Path(__file__).with_name('daen_language.py')]})
        pin=args.root/'tokenization-contract.json'
        if pin.exists() and load(pin)!=contract:raise ValueError('Resume contract differs; use a new output root')
        save(pin,contract);began=time.time();totals=Counter();reasons=Counter()
        info=dict(tokenizer_path=str((args.tokenizer/'tokenizer.json').resolve()),
                  chat_template_path=str((args.tokenizer/'chat_template.jinja').resolve()),vocab_size=65536,
                  template_mode='preserved_rendered_text',enable_thinking=False,
                  reasoning_policy='original_per_example_native_channels_preserved')
        save(args.root/'tokenized/tokenizer_info.json',info)
        for epoch in args.epochs:
            save(args.root/f'tokenized/epoch_{epoch}/tokenizer_info.json',info)
            n=len(np.load(base/f'epoch_{epoch}/inst_start.npy',mmap_mode='r'))
            jobs=[(i,min(i+args.chunk_rows,n)) for i in range(0,n,args.chunk_rows)]
            with ProcessPoolExecutor(max_workers=args.workers,initializer=init,initargs=(str(args.root),str(args.tokenizer),epoch)) as pool:
                futures={pool.submit(work,j):j for j in jobs}
                for done,f in enumerate(as_completed(futures),1):
                    try:r=f.result()
                    except Exception as exc:
                        for pending in futures:pending.cancel()
                        save(args.root/'progress.json',dict(status='failed',epoch=epoch,job=futures[f],error=repr(exc)))
                        pool.shutdown(wait=False,cancel_futures=True)
                        raise
                    totals.update({k:r[k] for k in ['rows','tokens','over_4097']});totals['original_rows']+=r['end']-r['start'];reasons.update(r['reasons'])
                    save(args.root/'progress.json',dict(status='running',epoch=epoch,completed_shards=done,total_shards=len(jobs),
                         elapsed_seconds=time.time()-began,totals=dict(totals),selection_reasons=dict(reasons),workers=args.workers))
                    if done%10==0:print(epoch,done,'/',len(jobs),dict(totals),flush=True)
        save(args.root/'tokenized-ready.json',dict(status='tokenized_source_shards_complete_not_training_promoted',
            totals=dict(totals),selection_reasons=dict(reasons),contract=contract,elapsed_seconds=time.time()-began))

if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__);p.add_argument('--root',type=Path,default=Path('data/dfm15-daen/v1'))
    p.add_argument('--tokenizer',type=Path,default=Path('data_io/trained_tokenizers/mimir_mini_dfm15_daen'))
    p.add_argument('--workers',type=int,default=64);p.add_argument('--epochs',type=int,nargs='+',default=[0,1,2])
    p.add_argument('--chunk-rows',type=int,default=25000);run(p.parse_args())
