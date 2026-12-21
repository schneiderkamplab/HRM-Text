"""Reserve 64 native packed bins outside the experiment's training token spans.

This is experiment-held-out evaluation, not unseen-pretraining validation.
"""
import argparse
import json
import os
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataset_new import V1Dataset,V1DatasetConfig
from multipack_sampler import MultipackDistributedBatchSampler
from models.common import IGNORE_LABEL_ID
from scripts.sample_continuation_epoch import digest,identity


def reserve(dataset, training, output):
    if output.exists(): raise FileExistsError(output)
    manifest=json.loads((training/'manifest.json').read_text())
    train_rows=[]
    for record in manifest['records']:
        path=training/record['file']
        if digest(path)!=record['sha256']: raise ValueError(f'Training replay changed: {path}')
        with np.load(path,allow_pickle=False) as data: train_rows.append(data['epoch_rows'])
    train_rows=np.unique(np.concatenate(train_rows))
    loader=V1Dataset(V1DatasetConfig(seed=0,dataset_path=str(dataset),batch_max_length=4096,
        drop_last_batch=True,target_only=True,rank=0,num_replicas=1))
    loader.set_epoch(3);loader._load_dataset_before_epoch_begin()
    indices=loader._data_indices
    paths=[dataset/'tokens.npy',dataset/'metadata.json']+list((dataset/'epoch_3').glob('*.npy'))
    before={str(p):identity(p) for p in paths}
    starts=np.concatenate([getattr(indices,k+'_start')[train_rows] for k in ('inst','resp')])
    ends=np.concatenate([getattr(indices,k+'_start')[train_rows]+getattr(indices,k+'_len')[train_rows] for k in ('inst','resp')])
    nonempty=ends>starts;starts,ends=starts[nonempty],ends[nonempty]
    order=np.argsort(starts);starts=starts[order];ends=np.maximum.accumulate(ends[order])
    candidates=np.arange(int(train_rows.max())+1,min(len(indices.inst_start),int(train_rows.max())+10001))
    allowed=np.ones(len(candidates),dtype=bool)
    for k in ('inst','resp'):
        lo=getattr(indices,k+'_start')[candidates];hi=lo+getattr(indices,k+'_len')[candidates]
        previous=np.searchsorted(starts,hi,side='left')-1
        overlaps=(previous>=0)&(ends[np.maximum(previous,0)]>lo)&(hi>lo)
        allowed &= ~overlaps
    candidates=candidates[allowed]
    lengths=np.asarray(loader._sampler.lengths)[candidates]
    sampler=iter(MultipackDistributedBatchSampler(4096,lengths,num_replicas=1,rank=0,drop_last_batch=True).iter_with_info())
    selections=[candidates[next(sampler)[0]] for _ in range(64)]
    selected=np.concatenate(selections)
    assert not np.intersect1d(selected,train_rows).size
    fd=os.open(dataset/'tokens.npy',os.O_RDONLY)
    spans=[]
    for k in ('inst','resp'):
        for row in selected:
            spans.append((int(loader._data.offset)+int(getattr(indices,k+'_start')[row])*loader._data.dtype.itemsize,
                          int(getattr(indices,k+'_len')[row])*loader._data.dtype.itemsize))
    def warm(span):
        offset,size=span
        if len(os.pread(fd,size,offset))!=size: raise IOError('Short token read')
    try:
        with ThreadPoolExecutor(max_workers=64) as pool: list(pool.map(warm,spans))
    finally: os.close(fd)
    stage=output.with_name(output.name+'.building');stage.mkdir(parents=True)
    records=[]
    source_rows=np.load(dataset/'epoch_3/source_rows.npy',mmap_mode='r',allow_pickle=False)
    for i,rows in enumerate(selections):
        batch,scalars=loader._load_batch(rows)
        arrays={k:v.numpy() for k,v in batch.items()}
        arrays.update(epoch_rows=rows,source_rows=source_rows[rows])
        path=stage/f'packed_{i:02d}.npz';np.savez(path,**arrays)
        with np.load(path,allow_pickle=False) as saved:
            assert all(np.array_equal(saved[k],v) for k,v in arrays.items())
        records.append(dict(file=path.name,sha256=digest(path),tokens=int(arrays['inputs'].size),
            supervised_tokens=int(np.count_nonzero(arrays['labels']!=IGNORE_LABEL_ID)),
            scalars={k:int(v) for k,v in scalars.items()}))
    assert before=={str(p):identity(p) for p in paths},'Dataset changed'
    receipt=dict(scope='Held out from 100-step experiment only; potentially seen during original training',
        selection='First 64 native 4096-token multipack bins after training rows, excluding any training token-span overlap',
        train_manifest_sha256=digest(training/'manifest.json'),category_coverage='unavailable: finalized epoch has no category sidecar',
        records=records,packed_sequences=64,source_occurrences=len(selected),
        tokens=sum(r['tokens'] for r in records),supervised_tokens=sum(r['supervised_tokens'] for r in records))
    (stage/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
    stage.rename(output)
    for path in output.iterdir(): path.chmod(0o444)
    output.chmod(0o555)
    print(json.dumps({k:v for k,v in receipt.items() if k!='records'},indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--dataset',type=Path,required=True)
    parser.add_argument('--training',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();reserve(args.dataset,args.training,args.output)
