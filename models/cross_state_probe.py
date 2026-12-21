"""Disposable, bounded attention probes for the two recurrent injection paths."""
from contextlib import contextmanager
import math
import torch
from models.common import unwrap_tensor
from models.layers import apply_rotary_pos_emb
from models.cross_state_injection import CrossStateAttention


@contextmanager
def record_cross_state_attention(model,*,queries_per_call=8,topk=8):
    if queries_per_call<1 or topk<1:raise ValueError('Positive probe limits required')
    records=[];hooks=[];calls={}
    def hook_for(name):
        @torch.no_grad()
        def capture(module,args,kwargs):
            if kwargs.get('cache') is not None:raise ValueError('Probe uses full packed replay, not decode cache')
            receiver,source=args;receiver=receiver.expand_as(source)
            if receiver.ndim!=2:raise ValueError('Packed token states required')
            norm=lambda x:torch.nn.functional.rms_norm(x,(x.shape[-1],),eps=module.eps)
            projected=module.gqkv_proj((norm(receiver),norm(source))).reshape(receiver.shape[0],4,module.num_heads,module.head_dim)
            gate,q,k,v=projected.unbind(1)
            if kwargs.get('cos_sin') is not None:
                q=apply_rotary_pos_emb(q,kwargs['cos_sin']);k=apply_rotary_pos_emb(k,kwargs['cos_sin'])
            cu=unwrap_tensor(kwargs['cu_seqlens']).cpu();prefix=unwrap_tensor(kwargs['prefix_lens']).cpu()
            real=int(cu.max());indices=torch.linspace(0,max(0,real-1),min(queries_per_call,real)).long().tolist()
            invocation=calls.get(name,0);calls[name]=invocation+1
            for index in indices:
                seq=next(i for i in range(len(cu)-1) if int(cu[i])<=index<int(cu[i+1]))
                start,end=int(cu[seq]),int(cu[seq+1]);p=int(prefix[seq]);limit=start+p if index<start+p else index+1
                scores=torch.einsum('hd,khd->hk',q[index].float(),k[start:limit].float())/math.sqrt(module.head_dim)
                probs=scores.softmax(-1);values,positions=probs.topk(min(topk,limit-start),dim=-1)
                entropy=-(probs*probs.clamp_min(1e-30).log()).sum(-1)
                records.append(dict(module=name,invocation=invocation,sequence=seq,query_position=index-start,
                    source_positions=positions.cpu().tolist(),probabilities=values.cpu().tolist(),
                    entropy=entropy.cpu().tolist(),prefix_mass=probs[:,:p].sum(-1).cpu().tolist(),
                    gate_mean_per_head=gate[index].float().sigmoid().mean(-1).cpu().tolist()))
        return capture
    try:
        for name,module in model.named_modules():
            if isinstance(module,CrossStateAttention):hooks.append(module.register_forward_pre_hook(hook_for(name),with_kwargs=True))
        if not hooks:raise ValueError('No cross-state injection modules found')
        yield records
    finally:
        for hook in hooks:hook.remove()
