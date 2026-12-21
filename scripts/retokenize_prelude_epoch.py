"""Immutable, resumable CPU conversion of every row of one sampled epoch.

A manifest pins source metadata/array identities and conversion code. Each
completed shard checksums the actual source IDs it consumed and every output.
No source selection, resampling, response truncation, or length-based rejection.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import numpy as np
from tokenizers import Tokenizer

sys.path.insert(0,str(Path(__file__).resolve().parent))
from prelude_data import structural_map, retokenize_row
from tokenize_hrm_hf import finalize_raw_array

FIELDS=('inst_start','inst_len','resp_start','resp_len')
STATE={}


def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(16*1024*1024),b''):
            h.update(b)
    return h.hexdigest()


def save(path,value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')


def identity(path):
    s=path.stat()
    return {'path':str(path.resolve()),'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'inode':s.st_ino}


def contract(source,tokenizer,old,chunk_rows):
    paths=[source/'tokens.npy']+[source/'epoch_0'/(f+'.npy') for f in (*FIELDS,'category_id')]
    return {'schema':1,'source_epoch':0,'rows':len(np.load(paths[1],mmap_mode='r')),
            'source':str(source.resolve()),'tokenizer':str(tokenizer.resolve()),'old_tokenizer':str(old.resolve()),
            'chunk_rows':chunk_rows,'input_arrays':[identity(p) for p in paths],
            'pinned_files':{str(p.resolve()):digest(p) for p in [source/'metadata.json',source/'chat_template.jinja',
                tokenizer/'tokenizer.json',tokenizer/'chat_template.jinja',tokenizer/'adaptation.json',old,
                Path(__file__),Path(__file__).with_name('prelude_data.py'),Path(__file__).with_name('tokenize_hrm_hf.py')]},
            'length_policy':'preserve_all; qualification required before training',
            'driver':'scripts/tokenize_hrm_hf.py sampled-epoch bounded-memory mode',
            'sample_policy':'every occurrence in original epoch order, including duplicates',
            'supervision_policy':'original response suffix plus explicit EOS; first target predicted by last prompt token',
            'source_checksum_policy':'actual source row indices and token slices SHA256 per shard; file identities checked before/after; no full-store hash claimed'}


def initialize(root):
    os.environ['TOKENIZERS_PARALLELISM']='false'
    root=Path(root); m=json.loads((root/'conversion-manifest.json').read_text())
    source=Path(m['source'])
    for info in m['input_arrays']:
        if identity(Path(info['path']))!=info:
            raise ValueError('Frozen source changed: '+info['path'])
    old=Tokenizer.from_file(m['old_tokenizer']);new=Tokenizer.from_file(str(Path(m['tokenizer'])/'tokenizer.json'))
    STATE.update(root=root,manifest=m,old=old,new=new,mapping=structural_map(old,new),
                 tokens=np.load(source/'tokens.npy',mmap_mode='r'),
                 arrays={f:np.load(source/'epoch_0'/(f+'.npy'),mmap_mode='r') for f in (*FIELDS,'category_id')})


def verify(target,manifest_sha):
    r=json.loads((target/'complete.json').read_text())
    if r['manifest_sha256']!=manifest_sha:
        raise ValueError('Shard uses a different conversion manifest')
    for name,sha in r['files'].items():
        if digest(target/name)!=sha:
            raise ValueError('Shard checksum mismatch: '+str(target/name))
    return r


def work(start):
    s=STATE; m=s['manifest'];end=min(start+m['chunk_rows'],m['rows'])
    root=s['root']; target=root/'shards'/f'{start:012d}-{end:012d}'
    manifest_sha=digest(root/'conversion-manifest.json')
    if (target/'complete.json').exists():
        return verify(target,manifest_sha)
    stage=target.with_suffix('.building')
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir(parents=True)
    values={f:[] for f in FIELDS}; offset=0; lengths=Counter(); counts=Counter();source_hash=hashlib.sha256()
    with (stage/'tokens.raw').open('wb', buffering=8*1024*1024) as stream:
        token_buffer=[]
        for row in range(start,end):
            raw=[]
            for kind in ('inst','resp'):
                a=int(s['arrays'][kind+'_start'][row]);n=int(s['arrays'][kind+'_len'][row])
                source_hash.update(np.asarray([row,a,n],dtype='<u8').tobytes())
                ids=s['tokens'][a:a+n]
                if len(ids)!=n:raise ValueError(f'Out-of-bounds source row {row}')
                source_hash.update(ids.astype('<i4',copy=False).tobytes());raw.append(ids)
            try:
                encoded=retokenize_row(*raw,s['old'],s['new'],s['mapping'])
            except Exception as e:
                save(stage/'failure.json',{'row':row,'error':repr(e)})
                raise ValueError(f'Source row {row} failed: {e}') from e
            for kind,ids in zip(('inst','resp'),encoded):
                values[kind+'_start'].append(offset);values[kind+'_len'].append(len(ids))
                token_buffer.append(ids);offset+=len(ids)
            length=sum(map(len,encoded));lengths[str(1<<(length-1).bit_length())]+=1
            counts['input_tokens']+=length-1;counts['supervised_tokens']+=len(encoded[1])
            counts['max_seq_len']=max(counts['max_seq_len'],length)
            counts['over_4096_inputs']+=length-1>4096
            if (row-start+1)%256 == 0:
                stream.write(np.concatenate(token_buffer).tobytes());token_buffer=[]
        if token_buffer:
            stream.write(np.concatenate(token_buffer).tobytes())
    finalize_raw_array(stage/'tokens.raw', stage/'tokens.npy', np.int32, offset)
    (stage/'tokens.raw').unlink()
    for f,v in values.items():np.save(stage/(f+'.npy'),np.asarray(v,dtype=np.int64))
    np.save(stage/'category_id.npy',s['arrays']['category_id'][start:end])
    for info in m['input_arrays']:
        if identity(Path(info['path']))!=info:raise ValueError('Source changed during conversion')
    r={'start':start,'end':end,'rows':end-start,'stored_tokens':offset,'counts':dict(counts),
       'length_bucket_upper_bounds':dict(lengths),'source_rows_sha256':source_hash.hexdigest(),
       'manifest_sha256':manifest_sha,'files':{p.name:digest(p) for p in stage.iterdir()}}
    save(stage/'complete.json',r);stage.rename(target)
    return r


def run(args):
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/'conversion.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        m=contract(args.source,args.tokenizer,args.old_tokenizer,args.chunk_rows)
        path=args.output/'conversion-manifest.json'
        if path.exists():
            if json.loads(path.read_text())!=m:raise ValueError('Immutable conversion manifest mismatch; use a new destination')
        else:
            save(path,m);path.chmod(0o444)
        if args.command=='init':return
        starts=range(args.start_shard*args.chunk_rows,m['rows'],args.chunk_rows)
        if args.num_shards is not None:
            starts=list(starts)[:args.num_shards]
        (args.output/'shards').mkdir(exist_ok=True)
        started=time.monotonic();done=0
        # Bound outstanding work; do not enqueue the entire corpus in memory.
        with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(str(args.output),)) as pool:
            iterator=iter(starts);pending=set()
            for _ in range(args.workers):
                start=next(iterator,None)
                if start is not None:pending.add(pool.submit(work,start))
            while pending:
                finished,pending=wait(pending,return_when=FIRST_COMPLETED)
                for future in finished:
                    r=future.result();done+=r['rows']
                    print(json.dumps({'start':r['start'],'end':r['end'],'rows_per_second':done/(time.monotonic()-started),'counts':r['counts']}),flush=True)
                    start=next(iterator,None)
                    if start is not None:pending.add(pool.submit(work,start))
        receipts=[verify(p,digest(path)) for p in sorted((args.output/'shards').iterdir()) if p.is_dir() and (p/'complete.json').exists()]
        lengths=Counter();counts=Counter()
        for r in receipts:
            lengths.update(r['length_bucket_upper_bounds'])
            for k,v in r['counts'].items():
                counts[k]=max(counts[k],v) if k=='max_seq_len' else counts[k]+v
        complete=sum(r['rows'] for r in receipts)==m['rows']
        save(args.output/'progress.json',{'completed_rows':sum(r['rows'] for r in receipts),'expected_rows':m['rows'],
            'complete':complete,'counts':dict(counts),'length_bucket_upper_bounds':dict(lengths),
            'training_ready':False,'requires':'full coverage, assembly, packing census, GPU length qualification and scheduler preflight'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['init','convert'])
    p.add_argument('--source',type=Path,default=Path('incoming/mimir-xl-20261015/data/sampled_dfm15'))
    p.add_argument('--tokenizer',type=Path,default=Path('data/models/prelude-gemma4-tokenizer'))
    p.add_argument('--old-tokenizer',type=Path,default=Path('/work/dfm/brainsurgery/models/gemma4_31b/tokenizer.json'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--chunk-rows',type=int,default=50000)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--start-shard',type=int,default=0)
    p.add_argument('--num-shards',type=int)
    a=p.parse_args()
    if a.workers<1 or a.chunk_rows<1 or a.start_shard<0 or (a.num_shards is not None and a.num_shards<1):p.error('Invalid shard/worker count')
    run(a)

if __name__=='__main__':main()
