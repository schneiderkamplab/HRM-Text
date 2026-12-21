"""Opt-in token-aligned H<->L cross-attention, preserving PrefixLM visibility.

Queries (and attention gates) come from the receiving recurrent state; keys and
values come from the other state. The receiver retains its residual connection.
No latent compression, cross-example attention, or unrestricted causal access.
"""
import torch
from torch import nn
from torch.nn import functional as F
from models.layers import Attention,LinearInit,Cache
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModelRecurrentBlock


class CrossProjection(nn.Module):
    def __init__(self,config):
        super().__init__();d=config.hidden_size
        self.gate_query=LinearInit(d,2*d,bias=False,init_std=config.init_config.in_std)
        self.key_value=LinearInit(d,2*d,bias=False,init_std=config.init_config.in_std)
    def forward(self,states):
        receiver,source=states
        return torch.cat((self.gate_query(receiver),self.key_value(source)),dim=-1)


class CrossStateAttention(Attention):
    def __init__(self,config):
        if config.attn_type!='prefixlm':raise ValueError('Cross-state experiment requires packed PrefixLM')
        super().__init__(config.hidden_size,config.hidden_size//config.num_heads,
            config.num_heads,config.num_heads,config.attn_type,
            prefixlm_fa4_impl=config.prefixlm_fa4_impl,
            prefixlm_fa4_grad_mask_impl=config.prefixlm_fa4_grad_mask_impl,
            prefixlm_fa4_output_combine_impl=config.prefixlm_fa4_output_combine_impl,
            init_std_in=config.init_config.in_std,init_std_out=config.init_config.attn_out_std)
        self.gqkv_proj=CrossProjection(config)
        self.eps=config.norm_eps
    def forward(self,receiver,source,**kwargs):
        receiver=receiver.expand_as(source)
        states=(F.rms_norm(receiver,(receiver.shape[-1],),eps=self.eps),
                F.rms_norm(source,(source.shape[-1],),eps=self.eps))
        return super().forward(states,**kwargs)


class CrossStateRecurrentBlock(HierarchicalReasoningModelRecurrentBlock):
    def __init__(self,config,concat=False):
        super().__init__(config)
        # Extra matrices must not change the RNG used to initialize the next
        # baseline stack or the existing embedding/head weights.
        device=next(self.core.parameters()).device
        devices=[device.index if device.index is not None else torch.cuda.current_device()] if device.type=='cuda' else []
        with torch.random.fork_rng(devices=devices):
            self.cross_injection = ConcatStateAttention(config) if concat else CrossStateAttention(config)
        self.create_cache=lambda **kw:dict(core=self.core.create_cache(**kw),
            injection=Cache.create(**kw,num_heads=config.num_heads*(2 if concat else 1),head_dim=config.hidden_size//config.num_heads))
    def forward(self,hidden_states,input_injection,stability_diagnostics=None,stability_scope=None,cache=None,**seq_info):
        injection_info=dict(seq_info)
        injection_info['cos_sin']=self.core.rotary_emb(injection_info.pop('position_ids',None))
        injected=self.cross_injection(hidden_states,input_injection,
            cache=cache['injection'] if cache is not None else None,
            stability_diagnostics=stability_diagnostics,
            stability_scope=(stability_scope+'/cross_injection') if stability_scope else None,**injection_info)
        combined=hidden_states+injected
        if stability_diagnostics is not None:
            stability_diagnostics.record_tensor(f'recurrent/{stability_scope}/cross_injected',injected,record_gradient=True)
        return self.core(combined,cache=cache['core'] if cache is not None else None,
            stability_diagnostics=stability_diagnostics,stability_scope=stability_scope,**seq_info)


class ConcatStateAttention(CrossStateAttention):
    """Self-attend over feature-concatenated states, then restore state width.

    Keep the original head dimension and double the head count. Packed sequence
    visibility, rotary positions and recurrence-specific caches remain unchanged.
    """
    def __init__(self, config):
        wide = config.model_copy(update={'hidden_size': 2*config.hidden_size,
                                         'num_heads': 2*config.num_heads})
        super().__init__(wide)
        self.o_proj = LinearInit(2*config.hidden_size, config.hidden_size,
            bias=False, init_std=wide.init_config.attn_out_std)

    def forward(self, receiver, source, **kwargs):
        joined = torch.cat((receiver.expand_as(source), source), dim=-1)
        joined = F.rms_norm(joined, (joined.shape[-1],), eps=self.eps)
        return Attention.forward(self, (joined, joined), **kwargs)
