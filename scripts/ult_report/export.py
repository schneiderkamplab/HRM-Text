"""Materialize ULT's tied logical blocks for standard TP1 Llama serving."""

import sys, json
from pathlib import Path
from unittest.mock import patch
import torch
from torch.nn import functional as F
from safetensors.torch import load_file, save_file
from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast
from models.baselines.sandwich import Sandwich
from models.baselines.nested_sandwich import NestedSandwich
from models.baselines.transformer_wrapper import TransformerWrapper

root = Path("logs/training/ult-report20").resolve()


def sdpa(q, k, v, causal, **kw):
    assert causal
    return (
        F.scaled_dot_product_attention(
            *(x.transpose(0, 1) for x in (q, k, v)), is_causal=True, enable_gqa=True
        )
        .transpose(0, 1)
        .contiguous()
    )


@torch.no_grad()
def export(name):
    src = root / "sources" / name
    dest = root / "exports" / name
    if (dest / "parity.json").exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    source = json.loads((src / "config.json").read_text())
    a = source["cfg"]["arch"]
    assert source["cfg"]["run_name"] == name and source["state"]["step"] == 50000
    assert (
        a["attn_type"] == "causal"
        and a["norm_type"] == "pre"
        and a["init_type"] == "lecun_normal"
    )
    assert (
        a.get("sandwich_injection", "none") == "none" and not a["attention_output_gate"]
    )
    assert (
        a["num_heads"],
        a["num_key_value_heads"],
        a["hidden_size"],
        a["rope_theta"],
    ) == (16, 4, 1024, 1000000)
    cls = {
        "baselines.sandwich@Sandwich": Sandwich,
        "baselines.nested_sandwich@NestedSandwich": NestedSandwich,
        "baselines.transformer_wrapper@TransformerWrapper": TransformerWrapper,
    }[a["name"]]
    native = cls(a | dict(max_seq_len=4096, vocab_size=262144)).eval()
    order = list(getattr(native, "execution_order", range(a["n_layers"])))
    w = load_file(src / "ema.safetensors")
    emb = w.pop("embed_tokens.embedding_weight") * 32
    head = w.pop("lm_head.weight")
    assert emb.shape == head.shape == (262144, 1024)
    native.load_state_dict(
        {k.removeprefix("model."): v for k, v in w.items()}, strict=True
    )
    meta = json.loads(
        Path("data/sampled_dfm15_decontaminated/metadata.json").read_text()
    )["tokenizer_info"]
    tok = PreTrainedTokenizerFast(
        tokenizer_file=meta["tokenizer_path"],
        fix_mistral_regex=True,
        bos_token="<bos>",
        eos_token="<turn|>",
        pad_token="<pad>",
    )
    tok.chat_template = Path(meta["chat_template_path"]).read_text()
    tok.init_kwargs["fix_mistral_regex"] = True
    assert tok.eos_token_id == 106
    tok.save_pretrained(dest)
    config = LlamaConfig(
        vocab_size=262144,
        hidden_size=1024,
        intermediate_size=2816,
        num_hidden_layers=len(order),
        num_attention_heads=16,
        num_key_value_heads=4,
        head_dim=64,
        rope_theta=1000000.0,
        rope_parameters={"rope_type": "default", "rope_theta": 1000000.0},
        rms_norm_eps=a["norm_eps"],
        max_position_embeddings=16384,
        tie_word_embeddings=False,
        pad_token_id=tok.pad_token_id,
        bos_token_id=tok.bos_token_id,
        eos_token_id=tok.eos_token_id,
        architectures=["LlamaForCausalLM"],
        dtype="bfloat16",
    )
    config.save_pretrained(dest)
    out = {
        "model.embed_tokens.weight": emb,
        "lm_head.weight": head,
        "model.norm.weight": torch.ones(1024),
    }
    for i, j in enumerate(order):
        d = f"model.layers.{i}."
        s = f"model.layers.{j}."
        q, k, v = w[s + "attn.gqkv_proj.weight"].split([1024, 256, 256])
        g, u = w[s + "mlp.gate_up_proj.weight"].chunk(2)
        for key, value in [
            ("self_attn.q_proj", q),
            ("self_attn.k_proj", k),
            ("self_attn.v_proj", v),
            ("self_attn.o_proj", w[s + "attn.o_proj.weight"]),
            ("mlp.gate_proj", g),
            ("mlp.up_proj", u),
            ("mlp.down_proj", w[s + "mlp.down_proj.weight"]),
            ("input_layernorm", torch.ones(1024)),
            ("post_attention_layernorm", torch.ones(1024)),
        ]:
            out[d + key + ".weight"] = value
    with torch.device("meta"):
        hf = LlamaForCausalLM(config).eval()
    hf.load_state_dict(out, assign=True, strict=True)
    hf.model.rotary_emb = type(hf.model.rotary_emb)(config=config, device="cpu")
    ids = tok.apply_chat_template(
        [dict(role="user", content="Hvad er 2 + 2?")],
        tokenize=True,
        add_generation_prompt=True,
        enable_thinking=False,
        return_dict=False,
    )
    x = torch.tensor(ids, dtype=torch.long)
    with patch("models.layers.flash_attn_varlen_prefixlm", sdpa):
        _, h = native(None, emb[x], position_ids=torch.arange(len(ids)))
    ref = F.linear(h[-1], head)
    cache = hf(x[None, :-1], use_cache=True, logits_to_keep=1).past_key_values
    decoded = hf(x[None, -1:], past_key_values=cache, use_cache=True).logits[0, -1]
    full = hf(x[None], use_cache=False, logits_to_keep=1).logits[0, -1]
    errors = [float((y - ref).norm() / ref.norm()) for y in (full, decoded)]
    print(name, errors, flush=True)
    assert max(errors) < 0.0002
    save_file(
        {k: v.bfloat16().contiguous() for k, v in out.items()},
        dest / "model.safetensors",
        metadata={"format": "pt"},
    )
    bf = LlamaForCausalLM.from_pretrained(
        dest, dtype=torch.bfloat16, local_files_only=True
    ).eval()
    score = bf(x[None], use_cache=False, logits_to_keep=1).logits[0, -1].float()
    err = float((score - ref).norm() / ref.norm())
    print("bf16", err, flush=True)
    assert err < 0.15 and score.isfinite().all()
    (dest / "scheduler_export_source.json").write_text(
        json.dumps(
            dict(
                checkpoint_path=str(src),
                checkpoint_tag="step_50000",
                use_ema=True,
                attention="causal",
                run_name=name,
            )
        )
    )
    (dest / "parity.json").write_text(
        json.dumps(
            dict(
                name=name,
                order=order,
                fp32_relative_error=errors,
                bf16_relative_error=err,
                ids=ids,
                top=score.topk(10).indices.tolist(),
            )
        )
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        export(name)
