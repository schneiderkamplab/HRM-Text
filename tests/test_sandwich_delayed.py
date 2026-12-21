"""Delayed memory, full gradient flow, causal isolation and export contracts."""
import copy
import types
import torch
from tests.test_sandwich import config, batch
from models.accelerator import set_accelerator_type
from models.baselines.sandwich import Sandwich
from models.lm_head import LMHead
from conversion.convert_to_hf import build_hf_config, convert_state_dict


def model():
    set_accelerator_type('cpu');torch.set_num_threads(1)
    cfg=config() | {'sandwich_injection':'delayed_cross_attention'}
    return LMHead(Sandwich(cfg),cfg),cfg


def test_delayed_unroll_and_all_parameter_gradients():
    torch.manual_seed(11);m,cfg=model();r=copy.deepcopy(m);b=batch()
    _,actual=m(None,b)
    seq={k:v for k,v in b.items() if k not in ('inputs','position_ids')}
    seq['cos_sin']=r.model.rotary_emb(b['position_ids'])
    embedding=r.embed_tokens(b['inputs']);prefix=r.model.layers[0](embedding,**seq)
    outputs=[];z=prefix
    for i in range(3):
        source=embedding if i==0 else prefix if i==1 else outputs[i-2]
        z=z+r.model.injection(z,source,**seq)
        for layer in r.model.layers[1:3]:z=layer(z,**seq)
        outputs.append(z)
    z=z+r.model.injection(z,outputs[-2],**seq)
    expected=r.lm_head(r.model.norm_f(r.model.layers[3](z,**seq)))
    torch.testing.assert_close(actual,expected)
    actual.square().sum().backward();expected.square().sum().backward()
    for (name,p),(other,q) in zip(m.named_parameters(),r.named_parameters()):
        assert name==other and p.grad is not None and torch.isfinite(p.grad).all()
        torch.testing.assert_close(p.grad,q.grad)


def test_future_target_cannot_change_earlier_logits():
    m,_=model();b=batch();altered=batch(torch.tensor([1,2,3,4,29]))
    with torch.no_grad():
        a=m(None,b)[1];c=m(None,altered)[1]
    torch.testing.assert_close(a[:4],c[:4])
    assert not torch.equal(a[4],c[4])


def test_export_has_injection_slots_and_no_diagonal_weights():
    m,cfg=model();hf=build_hf_config(cfg,types.SimpleNamespace(pad_token_id=0))
    assert hf['sandwich_injection']=='delayed_cross_attention'
    assert hf['num_hidden_layers']==12
    weights,_=convert_state_dict(m.state_dict(),cfg)
    assert 'model.injection.gqkv_proj.key_value.weight' in weights
    assert not any('A_log' in k or 'dt_bias' in k for k in weights)


def test_packed_documents_are_isolated_and_cache_slots_distinct():
    m,_=model()
    b=batch(torch.tensor([1,2,3,4,5,6]),prompt=2)
    b.update(position_ids=torch.tensor([0,1,2,0,1,2]),
        prefix_lens=torch.tensor([2,2],dtype=torch.int32),
        causal_lens=torch.tensor([1,1],dtype=torch.int32),
        cu_seqlens=torch.tensor([0,3,6],dtype=torch.int32),numseqs=torch.tensor(2),
        max_seqlen_prefix=torch.tensor(2),max_seqlen_causal=torch.tensor(1),max_seqlen_all=torch.tensor(3))
    c={**b,'inputs':torch.tensor([1,2,3,17,18,19])}
    with torch.no_grad():a=m(None,b)[1];changed=m(None,c)[1]
    torch.testing.assert_close(a[:3],changed[:3])
    cache=m.model.create_cache(max_batch_size=1,max_seq_len=8)
    tensors=[v.keys for v in cache['layers']+cache['injections']]
    assert len(tensors)==12 and len({x.data_ptr() for x in tensors})==12


def test_serving_cross_projection_and_gate_match_native(monkeypatch):
    """Exercise serving math on CPU; real paged attention is qualified at launch."""
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path('evaluation/vllm_plugins').resolve()))
    import sandwich_vllm as serving
    from models.layers import RotaryEmbedding,apply_rotary_pos_emb
    m,cfg=model();hf=types.SimpleNamespace(**build_hf_config(cfg,types.SimpleNamespace(pad_token_id=0)))
    class Linear(torch.nn.Module):
        def __init__(self,input_size,output_sizes,bias=False,**kw):
            super().__init__();out=sum(output_sizes) if isinstance(output_sizes,list) else output_sizes
            self.weight=torch.nn.Parameter(torch.empty(out,input_size))
        def forward(self,x):return torch.nn.functional.linear(x,self.weight),None
    class Rope(torch.nn.Module):
        def __init__(self,head_size,max_position,rope_parameters):
            super().__init__();self.hd=head_size;self.rope=RotaryEmbedding(head_size,max_position,10000.)
        def forward(self,pos,q,k):
            cs=self.rope(pos)
            return tuple(apply_rotary_pos_emb(x.reshape(len(pos),-1,self.hd),cs).flatten(-2) for x in (q,k))
    class Attention(torch.nn.Module):
        def __init__(self,num_heads,head_size,scale,**kw):
            super().__init__();self.h=num_heads;self.d=head_size;self.scale=scale
        def forward(self,q,k,v):
            tensors=[x.reshape(-1,self.h,self.d).transpose(0,1) for x in (q,k,v)]
            return torch.nn.functional.scaled_dot_product_attention(*tensors,scale=self.scale).transpose(0,1).flatten(-2)
    monkeypatch.setattr(serving.h,'MergedColumnParallelLinear',Linear)
    monkeypatch.setattr(serving.h,'RowParallelLinear',Linear)
    monkeypatch.setattr(serving.h,'get_rope',Rope)
    monkeypatch.setattr(serving.h,'PrefillPrefixLMAttention',Attention)
    exported=serving.DelayedCrossAttention(hf,None,'model.injection')
    exported.load_state_dict(m.model.injection.state_dict())
    receiver=torch.randn(3,64);source=torch.randn(3,64);b=batch(torch.tensor([1,2,3]),prompt=3)
    info={k:v for k,v in b.items() if k not in ('inputs','position_ids')};info['cos_sin']=m.model.rotary_emb(b['position_ids'])
    expected=m.model.injection(receiver,source,**info)
    actual=exported(b['position_ids'],receiver,source,0)
    torch.testing.assert_close(actual,expected,rtol=1e-5,atol=1e-6)
