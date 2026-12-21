"""Render audited story and non-story exchanges once, without future-turn leakage."""

from collections import Counter
from pathlib import Path
from unittest.mock import patch

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale.backing import OUT
from scripts.dfm16_scale.gaps import OUT as STRUCTURED
from scripts.dfm16_scale.generate import ROOT, prior
from scripts.dfm16_scale.select import content
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v13.expansion import writing_export as ex
from scripts.dfm16_v13.expansion.diversity import profile

FOLDER = ROOT / "candidate"
NAME = "edition"


def supplements():
    result = [p for p in prior() if p["group"] != "story"]
    for folder, name in [
        (STRUCTURED, "structured"),
        (OUT / "repair", "repair"),
        (OUT / "blank-repair", "answer"),
        (OUT / "math-repair", "math"),
    ]:
        path = folder / f"{name}-packets.jsonl"
        if file_hash(path) != load(folder / f"{name}-render.json")["packets_sha256"]:
            raise ValueError("supplement")
        result.extend(rows(path))
    return result


def render(data, folder):
    info = load(ex.DEST / "metadata.json")["tokenizer_info"].copy()
    info["chat_template_path"] = str(ex.DEST / "chat_template.jinja")
    renderer = ex.Renderer(info)
    spans = []
    buf = []
    for p in data:
        for i, (prompt, target) in enumerate(
            ex.story_loader.verify_turns(p["messages"], renderer)
        ):
            if (
                len(prompt) + len(target) > 4096
                or set(target) & {46, 47, 51, 105}
                or 50 in target[:-1]
            ):
                raise ValueError("token boundary")
            spans.append([p["id"], i, len(buf), len(prompt), len(target)])
            buf.extend(prompt + target)
    tokens = np.asarray(buf, dtype="<i4")
    path = folder / "tokens.suffix.npy"
    if not path.exists():
        np.save(path, tokens)
    if not np.array_equal(tokens, np.load(path)):
        raise ValueError("changed tokens")
    with patch.object(ex.admit, "OUT", folder):
        if ex.admit.scan():
            raise ValueError("benchmark overlap")
    return {
        "training_ready": False,
        "targets": spans,
        "review": {},
        "overlap": 0,
        "tokens": len(buf),
        "labels": sum(r[-1] for r in spans),
        "tokens_sha256": file_hash(path),
        "packets_sha256": file_hash(folder / f"{NAME}-packets.jsonl"),
        "tokenizer_sha256": file_hash(Path(info["tokenizer_path"])),
        "template_sha256": file_hash(Path(info["chat_template_path"])),
    }


def main():
    report = load(ROOT / "selection.json")
    if report["packets"] != file_hash(ROOT / "selection.jsonl") or any(
        file_hash(ROOT / k) != v for k, v in report["pins"].items()
    ):
        raise ValueError("selection")
    stories = list(rows(ROOT / "selection.jsonl"))
    data = stories + supplements()
    if len({p["id"] for p in data}) != len(data) or len(
        {p["family"] for p in data}
    ) != len(data):
        raise ValueError("duplicate")
    if len({content(p, 0).strip().casefold() for p in data}) != len(data):
        raise ValueError("request")
    FOLDER.mkdir(exist_ok=True)
    stats = {}
    for l in ("da", "en"):
        batch = [p for p in stories if p["language"] == l]
        if len(batch) != 1000 or any(
            p["group"] != "story" or len(p["messages"]) != 4 for p in batch
        ):
            raise ValueError(l)
        path = FOLDER / f"stories-{l}.jsonl"
        immutable_rows(path, [{"messages": p["messages"]} for p in batch])
        stats[l] = {
            "messages": file_hash(path),
            "tasks": Counter(p["task"] for p in batch),
            "authors": Counter(p["author"] for p in batch),
            "starts": Counter(words(content(p, 0))[0] for p in batch),
            "story": profile([content(p, 1) for p in batch]),
            "turns": Counter(len(p["messages"]) for p in batch),
        }
    immutable_rows(FOLDER / f"{NAME}-packets.jsonl", data)
    path = FOLDER / f"{NAME}-messages.jsonl"
    immutable_rows(path, [{"messages": p["messages"]} for p in data])
    result = render(data, FOLDER)
    immutable(FOLDER / f"{NAME}-render.json", result)
    immutable(
        FOLDER / f"{NAME}-receipt.json",
        {
            "training_ready": False,
            "distribution_ready": False,
            "selection": file_hash(ROOT / "selection.json"),
            "stats": stats,
            "render": result,
            "messages_sha256": file_hash(path),
        },
    )
    with patch.object(ex.story_loader, "ROOT", FOLDER):
        ex.story_loader.main(NAME)
    print(Counter(p["group"] for p in data), len(result["targets"]))


if __name__ == "__main__":
    main()
