"""Small two-rank CPU FSDP2 gradient comparison for repeated, shared layers."""
import copy
import os
import torch
import torch.distributed as dist
from torch.distributed.fsdp import fully_shard
from torch.distributed.device_mesh import init_device_mesh
from transformers import Qwen3Config
from models.prelude import PreludeHead, PreludeModel

def main():
    dist.init_process_group('gloo')
    rank = dist.get_rank()
    mesh = init_device_mesh('cpu', (dist.get_world_size(),))
    assert mesh.size() == 2
    for mode in ('plain','injected'):
        torch.manual_seed(7)
        c = Qwen3Config(vocab_size=97, hidden_size=32, intermediate_size=64, num_hidden_layers=36,
                        num_attention_heads=4,num_key_value_heads=2,head_dim=8,tie_word_embeddings=False)
        model = PreludeHead(PreludeModel(dict(hf_config=c.to_dict(),qualification_loop=mode)), {})
        reference = copy.deepcopy(model)
        for block in model.model.layers:
            fully_shard(block, mesh=mesh, reshard_after_forward=False)
        fully_shard(model, mesh=mesh, reshard_after_forward=False)
        batch = dict(inputs=torch.tensor([2,4+rank,6]),labels=torch.tensor([-100,6,2]),
                     position_ids=torch.arange(3),cu_seqlens=torch.tensor([0,3]),numseqs=torch.tensor(1))
        for net in (reference,model):
            net(None,batch)[1].backward()
        for (name,p),(other,q) in zip(reference.named_parameters(),model.named_parameters(),strict=True):
            assert name == other
            dist.all_reduce(p.grad)
            torch.testing.assert_close(q.grad.full_tensor(), p.grad/mesh.size(), atol=1e-5,rtol=1e-4)
        if rank==0:print(mode,'all reduced gradients match',flush=True)
    dist.destroy_process_group()

if __name__=='__main__':
    main()
