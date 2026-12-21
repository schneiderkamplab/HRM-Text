"""Small-width, full-depth two-pass qualification with an untied HF oracle."""
import copy

import pytest
import torch
from transformers import Qwen3Config, Qwen3ForCausalLM

from models.prelude import PreludeHead, PreludeModel


def pack(ids, lengths):
    return dict(inputs=torch.tensor(ids), position_ids=torch.cat([torch.arange(n) for n in lengths]),
                cu_seqlens=torch.tensor([0, *torch.tensor(lengths).cumsum(0)], dtype=torch.int32),
                numseqs=torch.tensor(len(lengths)))


@pytest.mark.parametrize('mode,alpha', [('plain', 1.), ('injected', 0.), ('injected', .5), ('injected', 1.)])
@pytest.mark.parametrize('passes', [2, 4])
def test_loop(mode, alpha, passes):
    torch.manual_seed(7)
    cfg = Qwen3Config(vocab_size=97, hidden_size=32, intermediate_size=48, num_hidden_layers=36,
                      num_attention_heads=4, num_key_value_heads=2, head_dim=8, tie_word_embeddings=False)
    cfg._attn_implementation = 'eager'
    hf = Qwen3ForCausalLM(cfg)
    model = PreludeHead(PreludeModel(dict(hf_config=cfg.to_dict(), qualification_loop=mode,
                                          qualification_alpha=alpha, qualification_middle_passes=passes)), {})
    model.load_hf_state(hf.state_dict())
    a, b = [4, 20, 6], [5, 9]
    batch = pack(a+b, [3, 2])
    if alpha == 0:
        ref = hf(torch.tensor([a])).logits[0]
        torch.testing.assert_close(model(None, batch)[1][:3], ref, atol=2e-6, rtol=2e-4)
    if mode == 'plain':
        blocks = hf.model.layers
        order = list(range(12)) + list(range(12, 24))*passes + list(range(24,36))
        hf.model.layers = torch.nn.ModuleList(copy.deepcopy(blocks[i]) for i in order)
        hf.config.num_hidden_layers = len(order)
        hf.config.layer_types = ['full_attention'] * len(order)
        for i, block in enumerate(hf.model.layers):
            block.self_attn.layer_idx = i
        ref = hf(torch.tensor([a])).logits[0]
        cache = hf(torch.tensor([a[:2]]), use_cache=True).past_key_values
        decode = hf(torch.tensor([a[2:]]), past_key_values=cache).logits[0, 0]
        native = model(None, batch)[1]
        torch.testing.assert_close(native[:3], ref, atol=2e-6, rtol=2e-4)
        torch.testing.assert_close(native[2], decode, atol=2e-6, rtol=2e-4)
        ref.sum().backward()
        native[:3].sum().backward()
        for i in range(12, 24):
            for name, param in blocks[i].named_parameters():
                grad = sum(hf.model.layers[j].get_parameter(name).grad for j in range(i,i+12*passes,12))
                torch.testing.assert_close(model.model.layers[i].get_parameter(name).grad, grad, atol=3e-5, rtol=3e-4)
        model.zero_grad()
    logits = model(None, batch)[1]
    separate = torch.cat([model(None, pack(ids, [len(ids)]))[1] for ids in (a, b)])
    torch.testing.assert_close(logits, separate)
    batch['labels'] = torch.tensor([-100, 6, 2, -100, 2])
    loss = model(None, batch)[1]
    torch.testing.assert_close(loss, torch.nn.functional.cross_entropy(logits, batch['labels']))
    loss.backward()
    if mode == 'injected':
        for param in model.model.injection.parameters():
            assert torch.isfinite(param.grad).all()
            assert bool(param.grad.abs().max() > 0) == (alpha > 0)


def test_injected_restart(tmp_path):
    torch.manual_seed(9)
    cfg = Qwen3Config(vocab_size=97, hidden_size=32, intermediate_size=48, num_hidden_layers=36,
                      num_attention_heads=4, num_key_value_heads=2, head_dim=8, tie_word_embeddings=False)
    def fresh():
        net = PreludeHead(PreludeModel(dict(hf_config=cfg.to_dict(), qualification_loop='injected',
                                            qualification_alpha=.5)), {})
        return net, torch.optim.AdamW(net.parameters(), lr=1e-4)
    def update(net, opt):
        batch = pack([3,5,7], [3])
        batch['labels'] = torch.tensor([-100,7,2])
        loss = net(None,batch)[1]
        loss.backward()
        opt.step()
        opt.zero_grad()
        return loss
    model, optimizer = fresh()
    update(model, optimizer)
    path = tmp_path/'resume.pt'
    torch.save((model.state_dict(),optimizer.state_dict()),path)
    other, resumed = fresh()
    weights, moments = torch.load(path, weights_only=True)
    other.load_state_dict(weights)
    resumed.load_state_dict(moments)
    torch.testing.assert_close(update(model,optimizer),update(other,resumed),atol=0,rtol=0)
    for p,q in zip(model.parameters(),other.parameters(),strict=True):
        torch.testing.assert_close(p,q,atol=0,rtol=0)
