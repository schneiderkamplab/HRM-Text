"""Native packed PrefixLM versus the independently packaged Mimir2 HF adapter."""
import torch
import pytest
from models.baselines.hrm_nocarry_bp_warmup import HierarchicalReasoningModel
from models.lm_head import LMHead
from test_cross_state_injection import config, reference


@pytest.mark.parametrize("h,l,vocab", [(2,3,32),(3,5,65536)])
def test_native_cross_state_export_logits_and_cache(monkeypatch,h,l,vocab):
    from transformers.models.mimir2.convert_mimir2_weights_to_hf import convert_checkpoint
    monkeypatch.setattr('models.layers.flash_attn_varlen_prefixlm', reference)
    torch.manual_seed(73)
    cfg = config() | {'attn_type': 'prefixlm', 'vocab_size': vocab, 'H_cycles': h, 'L_cycles': l, 'bp_max_steps': h*(l+1)}
    native = LMHead(HierarchicalReasoningModel(cfg), cfg).eval()
    exported = convert_checkpoint(native.state_dict(), cfg)
    ids = torch.tensor([[1, 2, 3, 4, 5], [6, 7, 8, 9, 10]])
    ids[1,-1] = vocab-1
    prefix = torch.tensor([[1, 1, 0, 0, 0], [1, 0, 0, 0, 0]])
    with torch.no_grad():
        hidden = native.model(None, native.embed_tokens(ids.flatten()), bp_steps=h*(l+1),
            cu_seqlens=torch.tensor([0, 5, 10]), prefix_lens=torch.tensor([2, 1]),
            position_ids=torch.arange(5).repeat(2))[1]
        expected = native.lm_head(hidden).reshape(2, 5, vocab)
        actual = exported(ids, token_type_ids=prefix, use_cache=False).logits
        torch.testing.assert_close(actual, expected, rtol=2e-5, atol=2e-5)
        cached = exported(ids[:, :3], token_type_ids=prefix[:, :3], use_cache=True)
        for pos in [3, 4]:
            cached = exported(ids[:, pos:pos+1], token_type_ids=prefix[:, pos:pos+1],
                attention_mask=torch.ones(2, pos+1, dtype=torch.long),
                past_key_values=cached.past_key_values, use_cache=True)
            torch.testing.assert_close(cached.logits[:, 0], expected[:, pos], rtol=2e-5, atol=2e-5)


def test_scheduler_export_selects_mimir2_for_both_layout_options(tmp_path):
    import json
    from types import SimpleNamespace
    from conversion.convert_to_hf import build_hf_config, convert_state_dict, validate_hf_state
    cfg=config() | {'attn_type':'prefixlm','vocab_size':32}
    native=LMHead(HierarchicalReasoningModel(cfg),cfg)
    tokenizer=SimpleNamespace(bos_token_id=1,eos_token_id=2,pad_token_id=0)
    exported_config=build_hf_config(cfg,tokenizer)
    assert exported_config['model_type']=='mimir2'
    assert exported_config['architectures']==['Mimir2ForCausalLM']
    assert exported_config['recurrent_cross_attention']
    (tmp_path/'config.json').write_text(json.dumps(exported_config))
    split,_=convert_state_dict(native.state_dict(),cfg,weight_layout='hf_split')
    serving,dropped=convert_state_dict(native.state_dict(),cfg,weight_layout='vllm_packed')
    assert split.keys()==serving.keys() and not dropped
    validate_hf_state(tmp_path,serving)


@pytest.mark.parametrize("cross_attention", [False, True])
def test_preserved_daen_tokenizer_export_semantics(tmp_path, cross_attention):
    import json
    from pathlib import Path
    from tokenizers import Tokenizer
    from transformers import AutoTokenizer
    from conversion.convert_to_hf import load_tokenizer,set_tokenizer_special_tokens,build_hf_config
    source=Path('data_io/trained_tokenizers/mimir_mini_dfm15_daen').resolve()
    info=dict(tokenizer_path=str(source/'tokenizer.json'),chat_template_path=str(source/'chat_template.jinja'),template_mode='preserved_rendered_text')
    native=Tokenizer.from_file(info['tokenizer_path'])
    exported=set_tokenizer_special_tokens(load_tokenizer(source),info)
    assert len(exported)==65536
    assert (exported.bos_token_id,exported.eos_token_id,exported.pad_token_id)==(2,16,0)
    exported.save_pretrained(tmp_path)
    reload=AutoTokenizer.from_pretrained(tmp_path,local_files_only=True,fix_mistral_regex=False)
    for text in ['Dansk: æøå! English—text.','<|turn>model\nSvar.<turn|>','x = f(a, b)\nreturn x']:
        assert native.encode(text,add_special_tokens=False).ids==reload.encode(text,add_special_tokens=False)
    assert reload.chat_template==Path(info['chat_template_path']).read_text()
    cfg=config()|info|dict(H_cycles=3,L_cycles=5,bp_max_steps=18,vocab_size=65536,recurrent_cross_attention=cross_attention)
    hf=build_hf_config(cfg,exported)
    assert hf['model_type']==('mimir2' if cross_attention else 'hrm_text') and hf['eos_token_id']==16
    assert hf['H_cycles']==3 and hf['L_cycles']==5
