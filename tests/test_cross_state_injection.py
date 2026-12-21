import torch
from torch.nn import functional as F
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModel


def config(cross=True):
    return dict(hidden_size=16,num_heads=2,n_layers=2,half_layers=True,expansion=1,
        norm_type='pre',norm_eps=1e-6,init_type='lecun_normal',pos_emb_type='rope',
        rope_theta=10000,max_seq_len=16,H_cycles=2,L_cycles=3,bp_min_steps=2,
        bp_max_steps=8,bp_warmup_ratio=.2,fwd_bwd_dtype='float32',recurrent_cross_attention=cross)


def reference(q,k,v,causal,cu_seqlens,prefix_lens,**kw):
    mask=torch.zeros(q.shape[0],q.shape[0],dtype=torch.bool)
    for n in range(len(prefix_lens)):
        start,end=map(int,cu_seqlens[n:n+2]);prefix=int(prefix_lens[n])
        for i in range(start,end):mask[i,start:start+prefix if i<start+prefix else i+1]=True
    return F.scaled_dot_product_attention(q.transpose(0,1),k.transpose(0,1),v.transpose(0,1),attn_mask=mask).transpose(0,1)


def test_extra_injection_matrices_preserve_backbone_initialization():
    torch.manual_seed(42);a=HierarchicalReasoningModel(config(False))
    torch.manual_seed(42);b=HierarchicalReasoningModel(config())
    for name,value in a.state_dict().items():torch.testing.assert_close(value,b.state_dict()[name],rtol=0,atol=0)
    assert any('H_level.cross_injection' in k for k in b.state_dict())
    assert any('L_level.cross_injection' in k for k in b.state_dict())


def test_packed_prefixlm_no_future_or_cross_sequence_leakage_and_both_paths_train(monkeypatch):
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm',reference)
    torch.manual_seed(42);model=HierarchicalReasoningModel(config())
    x=torch.randn(8,16,requires_grad=True)
    info=dict(cu_seqlens=torch.tensor([0,4,8]),prefix_lens=torch.tensor([2,1]),position_ids=torch.tensor([0,1,2,3,0,1,2,3]))
    y=model(None,x,bp_steps=8,**info)[1]
    changed=x.detach().clone();changed[3]+=torch.randn(16)*10;changed[4:]+=torch.randn(4,16)*10
    z=model(None,changed,bp_steps=8,**info)[1]
    torch.testing.assert_close(y[:3],z[:3],rtol=0,atol=0)
    # Gradient proves isolation through every recurrent H/L exchange, not only
    # the mask used by a single attention operation.
    isolated=torch.autograd.grad(y[2].square().sum(),x,retain_graph=True)[0]
    assert torch.count_nonzero(isolated[3:])==0
    y.square().sum().backward()
    for level in (model.H_level,model.L_level):
        for p in level.cross_injection.parameters():
            assert p.grad is not None and torch.isfinite(p.grad).all()
            assert p.grad.abs().sum()>0


def test_cached_generation_matches_packed_prefixlm_recurrent_exchange(monkeypatch):
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm',reference)
    torch.manual_seed(99);model=HierarchicalReasoningModel(config()).eval()
    x=torch.randn(6,16)
    cache=model.create_cache(max_batch_size=1,max_seq_len=8,dtype=torch.float32,device='cpu')
    with torch.no_grad():
        model(None,x[:4].unsqueeze(0),cache=cache,bp_steps=8,
            position_ids=torch.arange(4),cache_lengths=torch.zeros(1,dtype=torch.int32))
        for pos in [4,5]:
            actual=model(None,x[pos:pos+1].unsqueeze(0),cache=cache,bp_steps=8,
                position_ids=torch.tensor([[pos]]),cache_lengths=torch.tensor([pos],dtype=torch.int32))[1][0,0]
            expected=model(None,x[:pos+1],bp_steps=8,cu_seqlens=torch.tensor([0,pos+1]),
                prefix_lens=torch.tensor([4]),position_ids=torch.arange(pos+1))[1][-1]
            torch.testing.assert_close(actual,expected,rtol=2e-5,atol=2e-5)


def test_disposable_probe_captures_both_directions_without_changing_outputs(monkeypatch):
    from models.cross_state_probe import record_cross_state_attention
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm',reference)
    torch.manual_seed(3);model=HierarchicalReasoningModel(config()).eval();x=torch.randn(8,16)
    info=dict(cu_seqlens=torch.tensor([0,4,8]),prefix_lens=torch.tensor([2,1]),position_ids=torch.tensor([0,1,2,3,0,1,2,3]))
    expected=model(None,x,bp_steps=8,**info)[1]
    with record_cross_state_attention(model,queries_per_call=8,topk=8) as rows:
        actual=model(None,x,bp_steps=8,**info)[1]
    torch.testing.assert_close(actual,expected,rtol=0,atol=0)
    assert len(rows)==8*8
    assert {r['module'] for r in rows}=={'H_level.cross_injection','L_level.cross_injection'}
    for r in rows:
        prefix=[2,1][r['sequence']];limit=prefix if r['query_position']<prefix else r['query_position']+1
        assert all(pos<limit for head in r['source_positions'] for pos in head)
        assert all(abs(sum(head)-1)<1e-6 for head in r['probabilities'])
