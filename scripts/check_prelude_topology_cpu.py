"""CPU/Gloo DCP replica removal and recreation; exact model/AdamW state values."""
import argparse, os, json
from pathlib import Path
import torch
import torch.distributed as dist
import torch.distributed.checkpoint as dcp
from torch.distributed.device_mesh import init_device_mesh
from torch.distributed.tensor import distribute_tensor, Shard, Replicate


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--phase',choices=['source','single','return'],required=True);p.add_argument('--shard-degree',type=int,default=2);a=p.parse_args()
    torch.set_num_threads(1);dist.init_process_group('gloo');rank=dist.get_rank();world=dist.get_world_size()
    assert world in (a.shard_degree,2*a.shard_degree)
    replicated=world==2*a.shard_degree
    shape=(2,a.shard_degree) if replicated else (a.shard_degree,)
    mesh=init_device_mesh('cpu',shape);placements=[Replicate(),Shard(0)] if replicated else [Shard(0)]
    expected={f'{part}.{name}':torch.arange(256,dtype=torch.float32).reshape(32,8)*(i+1)/100
              for i,part in enumerate(['model','optim.exp_avg','optim.exp_avg_sq']) for name in ['weight','other']}
    expected['optim.step']=torch.tensor(71000.)
    def make(empty):
        return {k:(distribute_tensor(torch.zeros_like(v) if empty else v,mesh,placements) if v.ndim else v.clone().zero_() if empty else v.clone()) for k,v in expected.items()}
    state=make(a.phase!='source')
    if a.phase!='source':
        src=a.root/('source' if a.phase=='single' else 'single')
        dcp.load(state,checkpoint_id=src)
        for k,t in state.items():
            value=t.full_tensor() if t.ndim else t
            torch.testing.assert_close(value,expected[k],rtol=0,atol=0)
    dcp.save(state,checkpoint_id=a.root/a.phase)
    if rank==0:(a.root/f'{a.phase}.json').write_text(json.dumps(dict(passed=True,world=world,mesh=shape,tensors=len(state),exact=True)))
    dist.destroy_process_group()
if __name__=='__main__':main()
