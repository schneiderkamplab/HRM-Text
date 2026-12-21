"""Replay exact trainer packing, including the partial final optimizer update."""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from multipack_sampler import MultipackDistributedBatchSampler


def census(dataset,world_size,accumulation,budget):
    if budget%(world_size*accumulation):raise ValueError('Token budget must divide world size times accumulation')
    local=budget//(world_size*accumulation)
    e=dataset/'epoch_0'
    lengths=np.load(e/'inst_len.npy',mmap_mode='r')+np.load(e/'resp_len.npy',mmap_mode='r')-1
    if not len(lengths) or int(lengths.min())<1 or int(lengths.max())>local:
        raise ValueError('An example exceeds the physical microbatch capacity; choose a qualified larger bucket')
    sampler=MultipackDistributedBatchSampler(batch_max_length=local,lengths=lengths,
        num_replicas=world_size,rank=0,drop_last_batch=False,include_partial=True)
    microbatches=0;tokens=0;end=0
    for _,info in sampler.iter_with_info():
        microbatches+=1;tokens+=info['global_batch_totlen'];end=info['global_row_end']
    if end!=len(lengths) or tokens!=int(lengths.sum()):raise ValueError('Packing did not preserve the complete epoch')
    return {'world_size':world_size,'gradient_accumulation_steps':accumulation,'global_batch_size':budget,
        'local_batch_tokens':local,'rows':end,'input_tokens':tokens,'microbatches':microbatches,
        'optimizer_updates':math.ceil(microbatches/accumulation),'final_update_microbatches':(microbatches-1)%accumulation+1,
        'max_input_length':int(lengths.max()),'preserve_epoch_tail':True}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True)
    p.add_argument('--world-size',type=int,default=8);p.add_argument('--accumulation',type=int,required=True)
    p.add_argument('--budget',type=int,default=262144);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if min(a.world_size,a.accumulation,a.budget)<1:p.error('Positive batch parameters required')
    r=census(a.dataset,a.world_size,a.accumulation,a.budget)
    if r['optimizer_updates']<=5000:raise ValueError('Full-epoch schedule needs an endpoint beyond warmup')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
