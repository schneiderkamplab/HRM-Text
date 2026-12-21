"""Generate BF16 reference answers on CPU, then verify actual vLLM decoding on an idle GPU."""

import json, sys
from pathlib import Path
from training_suspend.protocol import atomic_write


def reference(path):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    strings = [
        "Hvad er 2 + 2?",
        "The capital of Spain is",
        "Hvad er hovedstaden i Danmark?",
        "Name the largest planet.",
        "Write a Python factorial function.",
        "What is 9 times 8?",
        "Translate house to Danish.",
        "Svar kort. Er solen en stjerne?",
        "Continue the pattern 2, 4, 8,",
        "A dog has how many legs?",
        "Which is heavier, water or air?",
        "What is the opposite of cold?",
    ]
    prompts = [
        tok.apply_chat_template(
            [dict(role="user", content=x)],
            tokenize=True,
            enable_thinking=False,
            add_generation_prompt=True,
            return_dict=False,
        )
        for x in strings
    ]
    assert prompts[0] == json.loads((path / "parity.json").read_text())["ids"]
    model = AutoModelForCausalLM.from_pretrained(
        path, dtype=torch.bfloat16, local_files_only=True
    ).eval()
    tokens = max(map(len, prompts))
    x = torch.tensor([[tok.pad_token_id] * (tokens - len(p)) + p for p in prompts])
    with torch.inference_mode():
        answers = model.generate(
            x,
            attention_mask=x.ne(tok.pad_token_id).long(),
            max_new_tokens=2,
            min_new_tokens=2,
            do_sample=False,
        )[:, -2:].tolist()
    atomic_write(path / "reference.json", dict(prompts=prompts, answers=answers))


def qualify(path):
    from vllm import LLM, SamplingParams

    ref = json.loads((path / "reference.json").read_text())
    llm = LLM(
        model=str(path),
        dtype="bfloat16",
        max_model_len=16384,
        max_num_seqs=1024,
        max_num_batched_tokens=16384,
        enable_prefix_caching=False,
        enforce_eager=True,
        gpu_memory_utilization=0.95,
        attention_backend="FLASH_ATTN",
    )
    tok = llm.get_tokenizer()
    cfg = json.loads((path / "config.json").read_text())
    assert tok.eos_token_id == cfg["eos_token_id"] == tok.convert_tokens_to_ids("<turn|>")
    assert tok.pad_token_id == cfg["pad_token_id"] == 0
    sample = tok.apply_chat_template(
        [dict(role="user", content="2+2?"), dict(role="assistant", content="4")],
        tokenize=False, enable_thinking=False, add_generation_prompt=False,
    )
    assert sample.rstrip().endswith(tok.eos_token)
    answers = llm.generate(
        [dict(prompt_token_ids=p) for p in ref["prompts"]],
        SamplingParams(temperature=0, max_tokens=2, ignore_eos=True),
    )
    pred = [list(r.outputs[0].token_ids) for r in answers]
    hits = [
        sum(a[i] == p[i] for a, p in zip(ref["answers"], pred, strict=True))
        for i in [0, 1]
    ]
    print(path, hits, flush=True)
    if hits[0] < 10 or hits[1] < 9:
        raise ValueError("vLLM parity failed")
    completions = llm.generate(
        [dict(prompt_token_ids=p) for p in ref["prompts"]],
        SamplingParams(temperature=0, max_tokens=256, skip_special_tokens=False),
    )
    rows = [dict(ids=list(r.outputs[0].token_ids), finish=r.outputs[0].finish_reason)
            for r in completions]
    atomic_write(path / "stop-probe.json", dict(eos=tok.eos_token_id, rows=rows))
    if not any(r["finish"] == "stop" for r in rows):
        raise ValueError("No natural stop in 12 probes. Inspect stop-probe.json")
    atomic_write(
        path / "gpu-parity.json", dict(matches=hits, predictions=pred, n=len(pred))
    )


if __name__ == "__main__":
    for p in sys.argv[2:]:
        (reference if sys.argv[1] == "reference" else qualify)(Path(p).resolve())
