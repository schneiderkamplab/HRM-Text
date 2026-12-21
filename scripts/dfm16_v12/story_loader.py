"""Reconstruct every target from the messages-only export and verify packed supervision."""

import argparse
import tempfile
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from dfm12.prepare import Renderer
from scripts.dfm16_qualify import loader
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_render import (
    OUT,
    ROOT,
    examples_from_messages,
    tokenize_example,
)


def verify_turns(messages, renderer):
    if not messages or len(messages) % 2:
        raise ValueError("dialogue length")
    turns = list(examples_from_messages(messages, []))
    if len(turns) * 2 != len(messages):
        raise ValueError("turn count")
    for i, turn in enumerate(turns):
        if turn.response != messages[2 * i + 1]["content"]:
            raise ValueError("response")
        prompt, target = tokenize_example(
            renderer.tokenizer, renderer.template, turn, False
        )
        # Compare with a separately rendered truncated dialogue to catch future context.
        prefix = list(examples_from_messages(messages[: 2 * i + 2], []))[-1]
        a, b = tokenize_example(renderer.tokenizer, renderer.template, prefix, False)
        if prompt != a or target != b or not target or not prompt:
            raise ValueError("prefix mismatch")
        yield prompt, target


def main(name):
    receipt = load(ROOT / f"{name}-receipt.json")
    render = load(ROOT / f"{name}-render.json")
    packets = ROOT / f"{name}-packets.jsonl"
    messages = ROOT / f"{name}-messages.jsonl"
    if (
        receipt["render"] != render
        or render["overlap"]
        or render["review"]
        or file_hash(messages) != receipt["messages_sha256"]
        or file_hash(packets) != render["packets_sha256"]
    ):
        raise ValueError("changed edition")
    meta = load(OUT / "metadata.json")
    info = meta["tokenizer_info"].copy()
    info["chat_template_path"] = str(OUT / "chat_template.jinja")
    if any(
        file_hash(Path(info[p])) != render[h]
        for p, h in [
            ("tokenizer_path", "tokenizer_sha256"),
            ("chat_template_path", "template_sha256"),
        ]
    ):
        raise ValueError("renderer changed")
    renderer = Renderer(info)
    buf, details = [], []
    for p, r in zip(rows(packets), rows(messages), strict=True):
        if r != {"messages": p["messages"]}:
            raise ValueError("export")
        for i, (prompt, target) in enumerate(verify_turns(r["messages"], renderer)):
            details.append([p["id"], i, len(buf), len(prompt), len(target)])
            buf.extend(prompt + target)
    if (
        details != render["targets"]
        or not details
        or len(buf) != render["tokens"]
        or sum(r[-1] for r in details) != render["labels"]
    ):
        raise ValueError("target spans")
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        root = Path(tmp)
        epoch = root / "epoch_0"
        epoch.mkdir()
        tokens = np.array(buf, dtype="<i4")
        np.save(root / "tokens.npy", tokens)
        if file_hash(root / "tokens.npy") != render["tokens_sha256"]:
            raise ValueError("token identity")
        a, b, y = np.array([r[2:] for r in details], dtype="u8").T
        arrays = [a, b, a + b, y]
        for field, v in zip(loader.FIELDS, arrays, strict=True):
            np.save(epoch / (field + ".npy"), v)
        immutable(
            root / "metadata.json",
            meta | {"training_ready": True, "total_length": len(tokens)},
        )
        ds = loader.V1Dataset(
            loader.V1DatasetConfig(
                seed=161205,
                dataset_path=str(root),
                batch_max_length=loader.CAP,
                drop_last_batch=False,
                target_only=True,
                preserve_epoch_tail=True,
                rank=0,
                num_replicas=1,
            )
        )
        ds._load_dataset_before_epoch_begin()
        seen = []
        batches = 0
        for batch, _ in ds._sampler.iter_with_info(0):
            loader.check(ds, batch, arrays, tokens, np.array([]))
            seen.extend(batch)
            batches += 1
        if sorted(seen) != list(range(len(details))):
            raise ValueError("loader coverage")
    result = {
        "training_ready": False,
        "messages_sha256": file_hash(messages),
        "tokens_sha256": render["tokens_sha256"],
        "checked": len(seen),
        "labels": render["labels"],
        "batches": batches,
    }
    immutable(ROOT / f"{name}-loader.json", result)
    print(result)
    return tokens, details


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("edition")
    main(parser.parse_args().edition)
