"""CPU-readable DCP tensor hashes, also comparable to local FSDP2 shards."""
import argparse, hashlib, io, json, os, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch
from torch.distributed.checkpoint import FileSystemReader
from torch.distributed.checkpoint.metadata import TensorStorageMetadata


def tensor_hash(t):
    t=t.detach().cpu().contiguous()
    return dict(shape=list(t.shape),dtype=str(t.dtype),sha256=hashlib.sha256(t.reshape(-1).view(torch.uint8).numpy()).hexdigest())


def key(name, offset):
    return name+'@'+','.join(map(str,offset or ()))


def checkpoint_hashes(directory):
    directory=Path(directory);meta=FileSystemReader(directory).read_metadata();result={}
    for index,storage in meta.storage_data.items():
        if not isinstance(meta.state_dict_metadata[index.fqn],TensorStorageMetadata):continue
        p=directory/storage.relative_path
        if p.stat().st_size<storage.offset+storage.length:raise ValueError(f'Truncated shard: {p}')
        with p.open('rb') as f:
            f.seek(storage.offset);value=torch.load(io.BytesIO(f.read(storage.length)),map_location='cpu',weights_only=True)
        result[key(index.fqn,index.offset)]=tensor_hash(value)
        del value
    models={n[6:] for n in meta.state_dict_metadata if n.startswith('model.')}
    for n in models:
        for field in ('exp_avg','exp_avg_sq','step'):
            assert f'optim.state.{n}.{field}' in meta.state_dict_metadata,(n,field)
    return result


def local_hashes(model,opt):
    from torch.distributed.checkpoint.state_dict import get_optimizer_state_dict
    from torch.distributed.checkpoint._nested_dict import flatten_state_dict
    from torch.distributed.tensor import DTensor
    from torch.distributed.tensor._utils import compute_local_shape_and_global_offset
    flat,_=flatten_state_dict({'model':model.state_dict(),'optim':get_optimizer_state_dict(model,opt)})
    result={}
    for name,value in flat.items():
        if not isinstance(value,torch.Tensor):continue
        if isinstance(value,DTensor):
            _,offset=compute_local_shape_and_global_offset(value.shape,value.device_mesh,value.placements)
            value=value.to_local()
        else:offset=[0]*value.ndim
        result[key(name,offset)]=tensor_hash(value)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    assert os.environ.get('CUDA_VISIBLE_DEVICES')=='', 'Run checkpoint CPU audit with CUDA_VISIBLE_DEVICES empty'
    data=checkpoint_hashes(a.checkpoint);a.output.write_text(json.dumps(data,sort_keys=True));print(json.dumps(dict(tensor_chunks=len(data),bytes=a.output.stat().st_size)))
