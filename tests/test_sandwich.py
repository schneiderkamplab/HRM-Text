import copy
import types
import pytest
import torch
from models.accelerator import set_accelerator_type
from models.baselines.sandwich import Sandwich, DiagonalInjection
from models.lm_head import LMHead
from conversion.convert_to_hf import build_hf_config, convert_state_dict, validate_vllm_packed_state


def config(attn='prefixlm'):
    return dict(name='baselines.sandwich@Sandwich', n_layers=4, prelude_layers=1,
        core_layers=2, coda_layers=1, recurrence=3, hidden_size=64, num_heads=2,
        expansion=1., attn_type=attn, init_type='fixed_normal', init_std=.02,
        norm_type='pre', norm_eps=1e-6, pos_emb_type='rope', rope_theta=10000.,
        max_seq_len=128, vocab_size=64)


def batch(ids=None, prompt=3):
    ids=torch.tensor([1,2,3,4,5]) if ids is None else ids
    n=len(ids)
    return dict(inputs=ids, position_ids=torch.arange(n), prefix_lens=torch.tensor([prompt],dtype=torch.int32),
        causal_lens=torch.tensor([n-prompt],dtype=torch.int32),cu_seqlens=torch.tensor([0,n],dtype=torch.int32),
        total_seqlen=torch.tensor(n),numseqs=torch.tensor(1),max_seqlen_prefix=torch.tensor(prompt),
        max_seqlen_causal=torch.tensor(n-prompt),max_seqlen_all=torch.tensor(n))


def test_initial_injection_and_gradients():
    m=DiagonalInjection(4);x=torch.randn(2,4,requires_grad=True);e=torch.randn_like(x,requires_grad=True)
    y=m(x,e);torch.testing.assert_close(y,x*torch.exp(torch.tensor(-1.))+e)
    y.square().sum().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in m.parameters())


@pytest.mark.parametrize('attn',['causal','prefixlm'])
def test_explicit_unroll_and_backward(attn):
    set_accelerator_type('cpu');torch.set_num_threads(1)
    cfg=config(attn);m=LMHead(Sandwich(cfg),cfg);r=copy.deepcopy(m);b=batch()
    _,actual=m(None,b)
    x=r.embed_tokens(b['inputs']);seq={k:v for k,v in b.items() if k not in ('inputs','position_ids')}
    seq['cos_sin']=r.model.rotary_emb(b['position_ids'])
    e=r.model.layers[0](x,**seq);z=e
    inj=r.model.injection
    for _ in range(3):
        dt=torch.nn.functional.softplus(inj.dt_bias)
        z=z*torch.exp(-dt*inj.A_log.exp())+dt*torch.nn.functional.linear(e,inj.input_adapter.weight)
        for layer in r.model.layers[1:3]:z=layer(z,**seq)
    expected=r.lm_head(r.model.norm_f(r.model.layers[3](z,**seq)))
    torch.testing.assert_close(actual,expected)
    actual.square().sum().backward();expected.square().sum().backward()
    for p,q in zip(m.parameters(),r.parameters()):
        assert p.grad is not None and torch.isfinite(p.grad).all()
        torch.testing.assert_close(p.grad,q.grad)
    assert m.model.execution_order==(0,1,2,1,2,1,2,3)


def test_export_contract_and_invalid_layout():
    cfg=config();m=LMHead(Sandwich(cfg),cfg)
    hf=build_hf_config(cfg,types.SimpleNamespace(pad_token_id=0))
    assert hf['architectures']==['SandwichForCausalLM'] and hf['num_hidden_layers']==8
    state,_=convert_state_dict(m.state_dict(),cfg);validate_vllm_packed_state(state)
    assert 'model.injection.A_log' in state and 'model.embed_tokens.weight' in state
    with pytest.raises(ValueError,match='vllm_packed'):convert_state_dict(m.state_dict(),cfg,weight_layout='hf_split')
    with pytest.raises(ValueError,match='n_layers'):Sandwich(cfg|{'n_layers':5})
    with pytest.raises(ValueError,match='positive'):Sandwich(cfg|{'recurrence':0})


@pytest.mark.parametrize('attn', ['causal', 'prefixlm'])
def test_sandwich24_no_injection_topologies(attn):
    from scripts.sandwich24_layouts import LAYOUTS
    set_accelerator_type('cpu')
    torch.set_num_threads(1)
    assert len(set(LAYOUTS)) == len(LAYOUTS) == 15
    for p, m, r, c in LAYOUTS:
        assert p + m + c == 12 and p + m*r + c == 24
        cfg = config(attn) | dict(n_layers=12, prelude_layers=p, core_layers=m,
                              recurrence=r, coda_layers=c, sandwich_injection='none')
        model = LMHead(Sandwich(cfg), cfg)
        assert not hasattr(model.model, 'injection')
        if attn == 'causal':
            with torch.no_grad():
                _, original = model(None, batch())
                _, changed = model(None, batch(torch.tensor([1, 2, 6, 4, 5])))
                torch.testing.assert_close(original[:2], changed[:2])
                assert not torch.equal(original[2], changed[2])
        ref = copy.deepcopy(model)
        b = batch()
        _, actual = model(None, b)
        x = ref.embed_tokens(b['inputs'])
        seq = {k:v for k,v in b.items() if k not in ('inputs','position_ids')}
        seq['cos_sin'] = ref.model.rotary_emb(b['position_ids'])
        for layers in [ref.model.layers[:p], *([ref.model.layers[p:p+m]] * r), ref.model.layers[p+m:]]:
            for layer in layers:
                x = layer(x, **seq)
        expected = ref.lm_head(ref.model.norm_f(x))
        torch.testing.assert_close(actual, expected)
        actual.square().sum().backward()
        expected.square().sum().backward()
        for u, v in zip(model.parameters(), ref.parameters(), strict=True):
            assert u.grad is not None and torch.isfinite(u.grad).all()
            torch.testing.assert_close(u.grad, v.grad)


def test_paper_gqa_sweep_and_untied_controls():
    from models.baselines.transformer_wrapper import TransformerWrapper
    from scripts.sandwich24_layouts import LAYOUTS
    set_accelerator_type('cpu')
    torch.set_num_threads(1)
    for p, m, r, c in (*LAYOUTS, (0, 12, 1, 0), (0, 24, 1, 0)):
        cfg = config('causal') | dict(n_layers=p+m+c, prelude_layers=p, core_layers=m,
            recurrence=r, coda_layers=c, sandwich_injection='none', rope_theta=1e6,
            num_heads=4, num_key_value_heads=1, attention_output_gate=False)
        model = LMHead((TransformerWrapper if r == 1 else Sandwich)(cfg), cfg)
        core = model.model
        cache = core.create_cache(max_batch_size=1, max_seq_len=8)
        assert len(cache) == p + r*m + c
        assert len({slot.keys.data_ptr() for slot in cache}) == len(cache)
        assert cache[0].keys.shape == (1, 8, 1, 16)
        ref = copy.deepcopy(model)
        b = batch()
        _, actual = model(None, b)
        x = ref.embed_tokens(b['inputs'])
        rope = ref.model.rotary_emb(b['position_ids'])
        from models.layers import apply_rotary_pos_emb
        import torch.nn.functional as F
        for layers in [ref.model.layers[:p], *([ref.model.layers[p:p+m]] * r), ref.model.layers[p+m:]]:
            for layer in layers:
                attn = layer.attn
                q, k, v = attn.gqkv_proj(layer.norm(x)).split((64, 16, 16), -1)
                q = apply_rotary_pos_emb(q.view(-1,4,16), rope)
                k = apply_rotary_pos_emb(k.view(-1,1,16), rope)
                h = F.scaled_dot_product_attention(q.transpose(0,1), k.transpose(0,1),
                    v.view(-1,1,16).transpose(0,1), is_causal=True, enable_gqa=True)
                x = x + attn.o_proj(h.transpose(0,1).reshape(-1,64))
                x = x + layer.mlp(layer.norm(x))
        expected = ref.lm_head(ref.model.norm_f(x))
        torch.testing.assert_close(actual, expected)
        actual.square().mean().backward()
        expected.square().mean().backward()
        for u, v in zip(model.parameters(), ref.parameters(), strict=True):
            assert u.grad is not None and torch.isfinite(u.grad).all()
            torch.testing.assert_close(u.grad, v.grad, atol=1e-6, rtol=1e-4)


@pytest.mark.parametrize('inner', [2, 3])
def test_nested_sandwich_two_outer_passes(inner):
    from models.baselines.nested_sandwich import NestedSandwich
    set_accelerator_type('cpu')
    torch.set_num_threads(1)
    cfg = config('causal') | dict(name='baselines.nested_sandwich@NestedSandwich',
        n_layers=12, prelude_layers=0, core_layers=6, coda_layers=6,
        recurrence=inner, sandwich_injection='none')
    m = LMHead(NestedSandwich(cfg), cfg)
    r = copy.deepcopy(m)
    expected_order = (tuple(range(6)) * inner + tuple(range(6, 12))) * 2
    assert m.model.execution_order == expected_order
    assert len(m.model.layers) == 12 and m.model.initial_carry(1, torch.float32) is None
    b = batch()
    _, actual = m(None, b)
    x = r.embed_tokens(b['inputs'])
    seq = {k:v for k,v in b.items() if k not in ('inputs','position_ids')}
    seq['cos_sin'] = r.model.rotary_emb(b['position_ids'])
    for _ in range(2):
        for _ in range(inner):
            for layer in r.model.layers[:6]:
                x = layer(x, **seq)
        for layer in r.model.layers[6:]:
            x = layer(x, **seq)
    expected = r.lm_head(r.model.norm_f(x))
    torch.testing.assert_close(actual, expected)
    actual.square().sum().backward()
    expected.square().sum().backward()
    for p, q in zip(m.parameters(), r.parameters(), strict=True):
        assert p.grad is not None and torch.isfinite(p.grad).all()
        torch.testing.assert_close(p.grad, q.grad)


@pytest.mark.parametrize('inner', [2, 3])
def test_grouped_matches_nested_layer_counts(inner):
    from collections import Counter
    from models.baselines.nested_sandwich import GroupedSandwich, NestedSandwich
    set_accelerator_type('cpu')
    torch.set_num_threads(1)
    cfg = config('causal') | dict(n_layers=12, prelude_layers=0, core_layers=6,
        coda_layers=6, recurrence=inner, sandwich_injection='none')
    torch.manual_seed(42)
    m = LMHead(GroupedSandwich(cfg), cfg)
    torch.manual_seed(42)
    r = LMHead(NestedSandwich(cfg), cfg)
    torch.testing.assert_close(m.state_dict(), r.state_dict())
    assert Counter(m.model.execution_order) == Counter(r.model.execution_order)
    assert m.model.execution_order != r.model.execution_order
    b = batch()
    _, actual = m(None, b)
    x = r.embed_tokens(b['inputs'])
    seq = {k:v for k,v in b.items() if k not in ('inputs','position_ids')}
    seq['cos_sin'] = r.model.rotary_emb(b['position_ids'])
    for layers, count in [(r.model.layers[:6], 2 * inner), (r.model.layers[6:], 2)]:
        for _ in range(count):
            for layer in layers:
                x = layer(x, **seq)
    expected = r.lm_head(r.model.norm_f(x))
    torch.testing.assert_close(actual, expected)
    actual.square().sum().backward()
    expected.square().sum().backward()
    for p, q in zip(m.parameters(), r.parameters(), strict=True):
        assert p.grad is not None
        torch.testing.assert_close(p.grad, q.grad)
