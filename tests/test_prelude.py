import copy
import torch
import pytest
from transformers import Qwen3Config, Qwen3ForCausalLM
from models.prelude import PreludeModel, PreludeHead


def models():
    torch.manual_seed(7)
    c = Qwen3Config(vocab_size=97, hidden_size=32, intermediate_size=64,
                    num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2,
                    head_dim=8, rms_norm_eps=1e-6, rope_theta=20000000,
                    tie_word_embeddings=False, attention_dropout=0)
    c._attn_implementation = 'eager'
    hf = Qwen3ForCausalLM(c).float()
    native = PreludeHead(PreludeModel({'hf_config': c.to_dict()}), {'head_chunk_size': 3})
    native.load_hf_state(hf.state_dict())
    return hf, native


def batch(ids, lengths=None):
    n = len(ids)
    lengths = lengths or [n]
    bounds = torch.tensor([0] + list(torch.tensor(lengths).cumsum(0)), dtype=torch.int32)
    return dict(inputs=torch.tensor(ids), position_ids=torch.cat([torch.arange(k) for k in lengths]),
                cu_seqlens=bounds, numseqs=torch.tensor(len(lengths)))


def test_hf_logits_loss_gradients_and_mapping():
    hf, native = models()
    b = batch([2, 6, 7, 1, 8, 9, 3])
    expected = hf(b['inputs'][None]).logits[0]
    actual = native(None, b)[1]
    torch.testing.assert_close(actual, expected, atol=2e-6, rtol=2e-5)
    labels = torch.tensor([-100, 7, 1, -100, 9, 3, 2])
    b['labels'] = labels
    loss = native(None, b)[1]
    ref_loss = torch.nn.functional.cross_entropy(expected, labels)
    torch.testing.assert_close(loss, ref_loss)
    loss.backward(); ref_loss.backward()
    for k, p in native.named_parameters():
        ref = dict(hf.named_parameters())[native.hf_key(k)]
        torch.testing.assert_close(p.grad, ref.grad, atol=2e-6, rtol=2e-4)
    hf.load_state_dict(native.hf_state_dict(), strict=True)
    bad = dict(hf.state_dict()); bad.pop('model.norm.weight')
    with pytest.raises(ValueError, match='parameter mismatch'):
        native.load_hf_state(bad)


def test_packing_isolation_and_empty_targets():
    _, native = models()
    b = batch([1, 2, 3, 4, 5], [3, 2])
    packed = native(None, b)[1]
    separate = torch.cat([native(None, batch([1,2,3]))[1], native(None, batch([4,5]))[1]])
    torch.testing.assert_close(packed, separate)
    b['labels'] = torch.full((5,), -100)
    loss = native(None, b)[1]
    assert loss.item() == 0
    loss.backward()
    for p in native.parameters():
        assert p.grad is not None and torch.count_nonzero(p.grad) == 0


def test_adamw_restart_exact():
    _, a = models()
    b = copy.deepcopy(a)
    opt = torch.optim.AdamW(a.parameters(), lr=1e-4, betas=(.9,.95), eps=1e-8, weight_decay=0)
    data = batch([1,2,3]); data['labels'] = torch.tensor([-100,3,2])
    a(None, data)[1].backward(); opt.step(); opt.zero_grad()
    b.load_state_dict(a.state_dict())
    other = torch.optim.AdamW(b.parameters())
    other.load_state_dict(copy.deepcopy(opt.state_dict()))
    for model, optimizer in ((a,opt),(b,other)):
        model(None,data)[1].backward(); optimizer.step()
    for x,y in zip(a.parameters(),b.parameters()):
        torch.testing.assert_close(x,y,rtol=0,atol=0)


def test_native_trainer_adamw_schedule_and_accumulation():
    from pretrain import PretrainConfig,TrainState,create_model_and_carry,train_accumulated_batches,update_lr
    from dataset_new import V1DatasetMeta
    from models.accelerator import set_accelerator_type
    hf,reference=models()
    c=PretrainConfig(arch=dict(name='prelude@PreludeModel',head='prelude@PreludeHead',hf_config=reference.model.config,
        head_chunk_size=3,attn_type='causal'),data=dict(path='unused',preserve_epoch_tail=True),
        global_batch_size=16,epochs=1,gradient_accumulation_steps=2,gradient_clip_norm=1,
        lr=1e-4,lr_auto=False,lr_min_ratio=.1,lr_warmup_steps=5000,weight_decay=0,beta1=.9,beta2=.95,
        optimizer='adamw',ema=None,fwd_bwd_dtype='float32',distributed_strategy='none',accelerator_type='cpu')
    meta=V1DatasetMeta(tokenizer_info={},vocab_size=97,exact_vocab_size=True,max_seq_len=8,total_length=16)
    model,carry,opt=create_model_and_carry(c,meta,8,torch.device('cpu'))
    assert isinstance(opt,torch.optim.AdamW) and opt.defaults['eps']==1e-8
    model.load_state_dict(reference.state_dict())
    state=TrainState(model,carry,opt,0,10000,torch.float32,False)
    for step,lr in ((0,0),(2500,5e-5),(5000,1e-4),(10000,1e-5)):
        state.step=step
        assert update_lr(c,state)==pytest.approx(lr)
    state.step=5001;update_lr(c,state)
    x=batch([1,2,3]);x['labels']=torch.tensor([-100,3,2])
    y=batch([4,5]);y['labels']=torch.tensor([-100,6])
    set_accelerator_type('cpu')
    metrics,skipped=train_accumulated_batches(c,0,state,[x,y],use_compiled=False)
    assert not skipped and torch.isfinite(metrics['loss'][0])
    assert all(v['exp_avg'].dtype==torch.float32 for v in opt.state.values())


def test_export_roundtrip(tmp_path):
    from pathlib import Path
    import json
    from conversion.prelude_export import export_checkpoint
    tokenizer=Path('data/models/prelude-gemma4-tokenizer')
    if not tokenizer.exists():pytest.skip('Local tokenizer unavailable')
    hf,native=models()
    # Small hidden model with real vocabulary exercises the actual export bundle.
    c=native.model.config | {'vocab_size':262145}
    native=PreludeHead(PreludeModel({'hf_config':c}),{})
    root=tmp_path/'checkpoint';root.mkdir()
    torch.save({'model':native.state_dict()},root/'unsharded_epoch_1.pt')
    (root/'checkpoint_state_epoch_1.json').write_text(json.dumps({'carry_policy':'none'}))
    out=tmp_path/'hf'
    export_checkpoint(root,1,None,out,{'hf_config':c},tokenizer)
    reloaded=Qwen3ForCausalLM.from_pretrained(out,dtype=torch.float32,attn_implementation='eager')
    b=batch([1,3,70,4])
    torch.testing.assert_close(native(None,b)[1],reloaded(b['inputs'][None]).logits[0],atol=2e-5,rtol=2e-5)
    assert json.loads((out/'generation_config.json').read_text())['eos_token_id']==[2,4,15]


def test_cpu_dcp_optimizer_restart(tmp_path):
    import torch.distributed.checkpoint as dcp
    from torch.distributed.checkpoint.state_dict import get_state_dict,set_state_dict
    _,model=models()
    opt=torch.optim.AdamW(model.parameters(),lr=1e-4,betas=(.9,.95),eps=1e-8,weight_decay=0)
    b=batch([1,2,3]);b['labels']=torch.tensor([-100,3,2])
    model(None,b)[1].backward();opt.step();opt.zero_grad()
    ms,os=get_state_dict(model,opt)
    dcp.save({'model':ms,'optim':os},checkpoint_id=tmp_path/'checkpoint')
    _,restored=models()
    other=torch.optim.AdamW(restored.parameters(),lr=1e-4,betas=(.9,.95),eps=1e-8,weight_decay=0)
    ms,os=get_state_dict(restored,other)
    dcp.load({'model':ms,'optim':os},checkpoint_id=tmp_path/'checkpoint')
    set_state_dict(restored,other,model_state_dict=ms,optim_state_dict=os)
    for m,o in ((model,opt),(restored,other)):
        m(None,b)[1].backward();o.step()
    for x,y in zip(model.parameters(),restored.parameters()):
        torch.testing.assert_close(x,y,atol=0,rtol=0)


def test_resume_contract_rejects_schedule_change():
    from models.prelude import validate_training_contract
    previous={'total_updates':10000,'lr_warmup_steps':5000}
    validate_training_contract(previous,dict(previous))
    with pytest.raises(ValueError,match='contract changed'):
        validate_training_contract(previous,previous | {'total_updates':10001})


@pytest.mark.parametrize("mode,count", [("full", 2), ("alternating", 1)])
def test_explicit_block_checkpoint_preserves_gradients(mode, count):
    from models.activation_checkpointing import apply_activation_checkpointing
    _, reference = models()
    candidate = copy.deepcopy(reference)
    assert len(apply_activation_checkpointing(candidate, mode)) == count
    b = batch([1, 2, 3, 4, 5], [3, 2])
    b['labels'] = torch.tensor([-100, 3, 2, -100, 2])
    expected = reference(None, b)[1]
    actual = candidate(None, b)[1]
    torch.testing.assert_close(actual, expected)
    expected.backward(); actual.backward()
    for a, b in zip(reference.parameters(), candidate.parameters()):
        torch.testing.assert_close(a.grad, b.grad)


@pytest.mark.parametrize('mode,expected', [('every_sixth', [0,6,12,18,24,30]), ('every_twelfth', [0,12,24])])
def test_sparse_checkpoint_selection(mode,expected):
    from models.activation_checkpointing import apply_activation_checkpointing
    from models.prelude import PreludeBlock
    _,small=models()
    stack=torch.nn.ModuleList([PreludeBlock(small.model.config) for _ in range(36)])
    selected=apply_activation_checkpointing(stack,mode)
    assert [i for i,block in enumerate(stack) if block in selected]==expected
