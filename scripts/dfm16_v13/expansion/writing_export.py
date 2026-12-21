"""Reproduce all review requests, export only reviewed messages and verify loader spans."""

from collections import Counter
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from dfm12.prepare import Renderer
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v6 import admit
from scripts.dfm16_v12 import story_loader
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.expansion import collection as c
from scripts.dfm16_v13.expansion.index import DEST
from scripts.dfm16_v13.expansion.writers import MODELS, OUT, ROOT, STYLE, items

NAME = "bilingual-02"


def replay():
    data, flags = c.build()
    if data != list(rows(OUT / "edition.jsonl")):
        raise ValueError("edition drift")
    briefs = list(rows(OUT / "briefs.jsonl"))
    pins = {}
    votes = {}
    old = verify.ROOT
    try:
        verify.ROOT = OUT
        for m in MODELS:
            for l, prompt in STYLE.items():
                verify.verify_batch(
                    "draft-" + l, m, prompt, items(briefs, l), pins, True
                )
            for tag, prompt in c.RUBRICS.items():
                votes[m, tag] = verify.verify_batch(tag, m, prompt, c.batch(data), pins)
    finally:
        verify.ROOT = old
    held = {}
    keep = []
    for p in data:
        k = p["id"]
        reasons = flags.get(k, []) + [
            m + "/" + tag for (m, tag), v in votes.items() if v[k, m] != "accept"
        ]
        if reasons:
            held[k] = reasons
        else:
            keep.append(p)
    prior = ROOT / "stories-02/dialogues-01"
    parent = [
        {
            **r,
            "group": "story",
            "task": r.get("followup", "creative"),
            "author": "codex",
            "split": "train-candidate",
        }
        for r in rows(prior / "candidates.jsonl")
    ]
    if len(parent) != 21 or len({p["family"] for p in parent + keep}) != len(
        parent
    ) + len(keep):
        raise ValueError("family")
    for f in ("briefs.jsonl", "blind.jsonl", "edition.jsonl"):
        pins[f] = file_hash(OUT / f)
    return parent + keep, {
        "prior": file_hash(prior / "receipt.json"),
        "pins": pins,
        "held": held,
        "new": Counter(p["language"] + "-" + p["group"] for p in keep),
    }


def render(data):
    info = load(DEST / "metadata.json")["tokenizer_info"].copy()
    info["chat_template_path"] = str(DEST / "chat_template.jinja")
    renderer = Renderer(info)
    buf = []
    spans = []
    for p in data:
        for i, (prompt, target) in enumerate(
            story_loader.verify_turns(p["messages"], renderer)
        ):
            if (
                len(prompt) + len(target) > 4096
                or set(target) & {46, 47, 51, 105}
                or 50 in target[:-1]
            ):
                raise ValueError("boundary")
            spans.append([p["id"], i, len(buf), len(prompt), len(target)])
            buf.extend(prompt + target)
    tokens = np.asarray(buf, dtype="<i4")
    path = OUT / "tokens.suffix.npy"
    if not path.exists():
        np.save(path, tokens)
    if not np.array_equal(np.load(path), tokens):
        raise ValueError("tokens")
    old = admit.OUT
    try:
        admit.OUT = OUT
        if admit.scan():
            raise ValueError("overlap")
    finally:
        admit.OUT = old
    return {
        "training_ready": False,
        "targets": spans,
        "review": c.screen(data[21:], data[:21] + c.exp.reference()),
        "overlap": 0,
        "tokens": len(buf),
        "labels": sum(r[-1] for r in spans),
        "tokens_sha256": file_hash(path),
        "packets_sha256": file_hash(OUT / f"{NAME}-packets.jsonl"),
        "tokenizer_sha256": file_hash(Path(info["tokenizer_path"])),
        "template_sha256": file_hash(Path(info["chat_template_path"])),
    }


def main():
    data, proof = replay()
    print(proof["new"], len(data), flush=True)
    immutable_rows(OUT / f"{NAME}-packets.jsonl", data)
    path = OUT / f"{NAME}-messages.jsonl"
    immutable_rows(path, [{"messages": p["messages"]} for p in data])
    report = render(data)
    immutable(OUT / f"{NAME}-render.json", report)
    immutable(
        OUT / f"{NAME}-receipt.json",
        {
            **proof,
            "render": report,
            "training_ready": False,
            "messages_sha256": file_hash(path),
        },
    )
    old = story_loader.ROOT
    try:
        story_loader.ROOT = OUT
        story_loader.main(NAME)
    finally:
        story_loader.ROOT = old


if __name__ == "__main__":
    main()
