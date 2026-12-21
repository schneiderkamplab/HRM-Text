import pytest
import torch
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModel
from models.lm_head import LMHead
from test_cross_state_injection import config, reference


def cfg():
    return config() | dict(recurrent_concat_attention=True,H_cycles=3,L_cycles=5,bp_max_steps=18,vocab_size=32,attn_type='prefixlm')


def test_initialization_and_parameter_count():
    torch.manual_seed(19);a=LMHead(HierarchicalReasoningModel(config(False)|{'vocab_size':32}),{'vocab_size':32})
    torch.manual_seed(19);b=LMHead(HierarchicalReasoningModel(cfg()),cfg())
    for n,p in a.named_parameters():torch.testing.assert_close(p,dict(b.named_parameters())[n],rtol=0,atol=0)
    assert sum(p.numel() for p in b.model.H_level.cross_injection.parameters())==18*16**2
    assert b.model.H_level.cross_injection.num_heads==4
    assert b.model.L_level.cross_injection.num_heads==4


def test_packed_isolation_and_gradients(monkeypatch):
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm',reference)
    m=HierarchicalReasoningModel(cfg());x=torch.randn(8,16,requires_grad=True)
    info=dict(cu_seqlens=torch.tensor([0,4,8]),prefix_lens=torch.tensor([2,1]),position_ids=torch.tensor([0,1,2,3,0,1,2,3]))
    y=m(None,x,bp_steps=18,**info)[1]
    g=torch.autograd.grad(y[2].square().sum(),x,retain_graph=True)[0];assert torch.count_nonzero(g[3:])==0
    y.square().sum().backward()
    for level in [m.H_level,m.L_level]:
        for p in level.cross_injection.parameters():assert p.grad is not None and torch.isfinite(p.grad).all() and p.grad.abs().sum()>0


def test_native_hf_packed_and_cached_parity(monkeypatch):
    from transformers.models.mimir2.convert_mimir2_weights_to_hf import convert_checkpoint
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm',reference)
    torch.manual_seed(41);c=cfg();native=LMHead(HierarchicalReasoningModel(c),c).eval();hf=convert_checkpoint(native.state_dict(),c)
    ids=torch.tensor([[1,2,3,4,5],[6,7,8,9,10]]);prefix=torch.tensor([[1,1,0,0,0],[1,0,0,0,0]])
    with torch.no_grad():
        hidden=native.model(None,native.embed_tokens(ids.flatten()),bp_steps=18,cu_seqlens=torch.tensor([0,5,10]),prefix_lens=torch.tensor([2,1]),position_ids=torch.arange(5).repeat(2))[1]
        expected=native.lm_head(hidden).reshape(2,5,32)
        actual=hf(ids,token_type_ids=prefix,use_cache=False).logits
        torch.testing.assert_close(actual,expected,rtol=2e-5,atol=2e-5)
        cached=hf(ids[:,:3],token_type_ids=prefix[:,:3],use_cache=True)
        for pos in [3,4]:
            cached=hf(ids[:,pos:pos+1],token_type_ids=prefix[:,pos:pos+1],attention_mask=torch.ones(2,pos+1,dtype=torch.long),past_key_values=cached.past_key_values,use_cache=True)
            torch.testing.assert_close(cached.logits[:,0],expected[:,pos],rtol=2e-5,atol=2e-5)
