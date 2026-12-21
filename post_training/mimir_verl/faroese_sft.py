"""One-pass Faroese reference SFT using the GRPO split HF parent."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

import pyarrow.parquet as pq
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, HrmTextForCausalLM

DATA = Path("data/faroese-rl/corpus-v2")
PARENT = Path("logs/analysis/mimir-verl-preparation-20261127/baseline-hf-split")
RUN = Path("logs/analysis/faroese-sft-10k-v1")
BOUNDARIES = (313, 625, 1250)


def examples(tokenizer, data=DATA, count=10000):
    refs = {r["id"]: r for r in map(json.loads, (data / "references-and-provenance.jsonl").read_text().splitlines())}
    result = []
    for row in pq.read_table(data / "train.parquet").to_pylist():
        key = row["extra_info"]["example_id"]
        ref = refs.pop(key)
        assert row["reward_model"]["ground_truth"] == key
        assert ref["english"] == row["extra_info"]["english"] and ref["reference"].strip()
        prompt = tokenizer.apply_chat_template(row["prompt"], tokenize=True, enable_thinking=False,
                                               add_generation_prompt=True, return_dict=True)["input_ids"]
        answer = tokenizer.encode(ref["reference"], add_special_tokens=False) + [tokenizer.eos_token_id]
        assert len(prompt) <= 512 and 1 < len(answer) <= 512
        result.append((key, prompt, answer))
    assert len(result) == count and not refs
    return result


def batch(rows, device):
    width = max(len(p) + len(a) for _, p, a in rows)
    ids = torch.zeros(len(rows), width, dtype=torch.long, device=device)
    prefix = torch.zeros_like(ids)
    labels = torch.full_like(ids, -100)
    mask = torch.zeros_like(ids)
    for i, (_, p, a) in enumerate(rows):
        end = len(p) + len(a)
        ids[i, :end] = torch.tensor(p + a)
        prefix[i, :len(p)] = 1
        mask[i, :end] = 1
        labels[i, len(p):end] = ids[i, len(p):end]
    return dict(input_ids=ids, attention_mask=mask, token_type_ids=prefix, labels=labels, use_cache=False)


def load(path, device):
    return HrmTextForCausalLM.from_pretrained(path, dtype=torch.float32, attn_implementation="sdpa").to(device)


def train(rows, device, smoke, parent=PARENT, run=RUN, boundaries=BOUNDARIES):
    world = int(os.environ.get("WORLD_SIZE", "1"))
    rank = int(os.environ.get("RANK", "0"))
    if world > 1:
        assert device == "cuda" and 8 % world == 0 and not smoke
        torch.cuda.set_device(int(os.environ["LOCAL_RANK"]))
        torch.distributed.init_process_group("nccl")
    digest = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
    checkpoints = run / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    step = 0 if smoke else max((s for s in boundaries if (checkpoints / str(s)).exists()), default=0)
    source = checkpoints / str(step) if step else parent
    model = load(source, device)
    wrapped = torch.nn.parallel.DistributedDataParallel(model, device_ids=[torch.cuda.current_device()]) if world > 1 else model
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-6, weight_decay=0)
    if step:
        state = torch.load(source / "cursor.pt", map_location="cpu")
        assert (state["digest"], state["ids"]) == (digest, [r[0] for r in rows[:step*8]])
        optimizer.load_state_dict(state["optimizer"])
    for update in range(step + 1, 2 if smoke else boundaries[-1] + 1):
        group = rows[:2] if smoke else rows[(update-1)*8:update*8]
        local = group[rank::world]
        inputs = batch(local, device)
        with torch.autocast(device, dtype=torch.bfloat16, enabled=device=="cuda"):
            output = wrapped(**inputs)
        if smoke:
            labels = inputs["labels"]
            assert torch.allclose(output.loss, F.cross_entropy(output.logits[:, :-1].float().reshape(-1, output.logits.size(-1)), labels[:, 1:].reshape(-1)), atol=1e-5)
            for i, (_, p, a) in enumerate(rows[:2]):
                assert labels[i, len(p)-1:len(p)+1].tolist() == [-100, a[0]]
            for pos, index, expect_equal in [(1, 0, False), (len(rows[0][1])+1, len(rows[0][1]), True)]:
                changed = dict(inputs, input_ids=inputs["input_ids"].clone())
                changed["input_ids"][0,pos] = 17
                with torch.no_grad(), torch.autocast(device, dtype=torch.bfloat16, enabled=device=="cuda"):
                    probe = model(**changed).logits[0,index]
                assert torch.equal(probe, output.logits[0,index]) == expect_equal
        weight = world * sum(len(a) for _, _, a in local) / sum(len(a) for _, _, a in group)
        (output.loss * weight).backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float("inf"), error_if_nonfinite=True)
        assert norm.item() > 0 and torch.isfinite(output.loss)
        probe_param = model.get_output_embeddings().weight
        before = probe_param[rows[0][2][0]].detach().clone() if smoke or update==1 else None
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        if before is not None:
            assert not torch.equal(before, probe_param[rows[0][2][0]])
        print(update, float(output.loss.detach()), float(norm), flush=True)
        if rank == 0 and (smoke or update in boundaries):
            with tempfile.TemporaryDirectory(dir=checkpoints) as tmp:
                path = Path(tmp) / "checkpoint"
                model.save_pretrained(path)
                with torch.no_grad():
                    reference = model(**inputs).logits[0,-1].detach().cpu()
                    restored = load(path, device).eval()
                    torch.testing.assert_close(restored(**inputs).logits[0,-1].cpu(), reference)
                    del restored
                if not smoke:
                    torch.save(dict(digest=digest, ids=[r[0] for r in rows[:update*8]],
                                    optimizer=optimizer.state_dict()), path / "cursor.pt")
                    path.rename(checkpoints / str(update))
        if world > 1 and update in boundaries:
            torch.distributed.barrier()
    if world > 1:
        torch.distributed.destroy_process_group()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["audit", "smoke", "train"])
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--parent", type=Path, default=PARENT)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--boundaries", type=int, nargs="+", default=BOUNDARIES)
    args = parser.parse_args()
    if sorted(set(args.boundaries)) != list(args.boundaries) or args.boundaries[0] < 1:
        parser.error("checkpoint boundaries must be positive and strictly increasing")
    dataset = examples(AutoTokenizer.from_pretrained(args.parent), args.data, args.boundaries[-1] * 8)
    print("Validated", len(dataset), "pairs. Maximum target tokens including EOS:", max(len(a) for _, _, a in dataset), flush=True)
    if args.action != "audit":
        train(dataset, args.device, args.action == "smoke", args.parent, args.run, args.boundaries)
