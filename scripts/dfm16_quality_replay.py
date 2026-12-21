"""Reproduce the paired-20261212 prompt selection with expanded coverage."""

import hashlib
import json
from pathlib import Path

from scripts.dfm16_quality_exposure import OUT

HOME = OUT / "replay"
TASKS = (
    "scala-sq",
    "faroese-semantic-relations",
    "fosent",
    "scala-lt",
    "szeged-ner",
    "ltzglue-la-binary",
    "norec",
    "eltec",
    "scala-uk",
    "norne-nn",
    "scala-da",
)
ROOT = Path(
    "logs/repairs/prelude-decontaminated-dfm/evals/step_200000/euroeval_log_root/step_200000"
)


def norm(s):
    return " ".join(s.split())


def sample(task):
    import pyarrow as pa

    base = ROOT / task
    path = next((base / "cache").rglob("*-val.arrow"))
    refs = pa.ipc.open_stream(pa.memory_map(str(path))).read_all().to_pylist()
    index = {}
    for r in refs:
        for t in ([r["text"]] if "text" in r else []) + (
            [" ".join(r["tokens"])] if "tokens" in r else []
        ):
            index.setdefault(norm(t), []).append(r)
    items = {}
    with (base / "proxy_payloads.jsonl").open() as f:
        for line in f:
            req = json.loads(line)["outgoing"]
            msg = req.get("messages", [])
            if len(msg) != 1:
                continue
            prompt = msg[0]["content"]
            matches = index.get(norm(prompt.split("\n\n")[0].partition(":")[2]), [])
            if len({json.dumps(r.get("labels", r.get("label"))) for r in matches}) != 1:
                continue
            key = hashlib.sha256(
                f"paired-20261212|{task}|{prompt}".encode()
            ).hexdigest()
            items[key] = {
                "id": key,
                "task": task,
                "prompt": prompt,
                "max_tokens": req["max_tokens"],
                "ref": matches[0],
            }
    if not items:
        raise ValueError(task)
    return [items[k] for k in sorted(items)[:200]]


def replay(tag, groups):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    src = f"exports/prelude-sft-lr2e5-decontaminated-dfm/step_{tag}000"
    if tag == "50":
        src = "logs/repairs/prelude-idioms-before-100k/exports/prelude-sft-lr2e5-decontaminated/step_50000"
    elif tag == "base":
        src = (
            Path.home()
            / ".cache/huggingface/hub/models--openeurollm--prelude-base/snapshots/bc971693b7c3a0928d88aaac758aa56f9ff20b72"
        )
    tok = AutoTokenizer.from_pretrained(
        "exports/prelude-sft-lr2e5-decontaminated-dfm/step_100000",
        padding_side="left",
        local_files_only=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        src, dtype=torch.bfloat16, attn_implementation="sdpa", local_files_only=True
    ).eval()
    path = HOME / (tag + ".jsonl")
    done = {json.loads(line)["id"] for line in path.open()} if path.exists() else set()
    with path.open("a") as f, torch.inference_mode():
        for group in groups:
            pending = [r for r in group if r["id"] not in done]
            for cap in sorted({r["max_tokens"] for r in pending}):
                rows = [r for r in pending if r["max_tokens"] == cap]
                for i in range(0, len(rows), 20):
                    batch = rows[i : i + 20]
                    texts = [
                        tok.apply_chat_template(
                            [{"role": "user", "content": r["prompt"]}],
                            tokenize=False,
                            add_generation_prompt=True,
                        )
                        for r in batch
                    ]
                    inp = tok(
                        texts,
                        return_tensors="pt",
                        padding=True,
                        add_special_tokens=False,
                        return_token_type_ids=False,
                    )
                    out = model.generate(
                        **inp,
                        max_new_tokens=cap,
                        do_sample=False,
                        eos_token_id=[2, 4, 15],
                        pad_token_id=tok.pad_token_id,
                    )
                    for r, t in zip(batch, out[:, inp.input_ids.shape[1] :]):
                        print(
                            json.dumps(
                                {
                                    "id": r["id"],
                                    "output": tok.decode(t, skip_special_tokens=True),
                                    "tokens": t.tolist(),
                                }
                            ),
                            file=f,
                        )
                    f.flush()
                    print(tag, group[0]["task"], i + len(batch), flush=True)


if __name__ == "__main__":
    import sys

    HOME.mkdir(exist_ok=True, parents=True)
    if not sys.argv[1:]:
        groups = [sample(t) for t in TASKS]
        print([len(g) for g in groups])
        (HOME / "items.json").write_text(json.dumps(groups))
    else:
        replay(sys.argv[1], json.loads((HOME / "items.json").read_text()))
