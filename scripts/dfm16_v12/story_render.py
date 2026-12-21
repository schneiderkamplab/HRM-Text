"""Exercise the inherited template on every edited turn and scan exact rendered tokens."""

import tempfile
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from dfm12.prepare import Renderer
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v12.story_editor import EDITION, ROOT, build
from scripts.dfm16_v12.story_gate import collision_index, validate
from scripts.dfm16_v12.story_positive import EXAMPLES
from scripts.dfm16_v12.unique import OUT
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example


def render(edition, expected):
    path = ROOT / (edition + "-packets.jsonl")
    data = list(rows(path))
    if data != expected or len({p["id"] for p in data}) != len(data):
        raise ValueError("edition changed")
    info = load(OUT / "metadata.json")["tokenizer_info"].copy()
    info["chat_template_path"] = str(OUT / "chat_template.jinja")
    renderer = Renderer(info)
    buf, details = [], []
    for p in data:
        if p["id"] == "en-151":
            p["speakers"] = ["Rabbit", "Squirrel"]
        validate(p)
        ms = p["messages"]
        examples = list(examples_from_messages(ms, []))
        if len(examples) * 2 != len(ms):
            raise ValueError("missing target")
        for i, ex in enumerate(examples):
            pair = tokenize_example(renderer.tokenizer, renderer.template, ex, False)
            if (
                not pair
                or sum(map(len, pair)) > 4096
                or ex.response != ms[2 * i + 1]["content"]
            ):
                raise ValueError("render")
            prompt, target = pair
            if any(t in target for t in (46, 47, 51, 105)) or 50 in target[:-1]:
                raise ValueError("control token")
            details.append([p["id"], i, len(buf), len(prompt), len(target)])
            buf.extend(prompt + target)
    previous = admit.OUT
    try:
        with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
            admit.OUT = Path(tmp)
            suffix = admit.OUT / "tokens.suffix.npy"
            np.save(suffix, np.asarray(buf, dtype="<i4"))
            hits = admit.scan()
            token_hash = file_hash(suffix)
    finally:
        admit.OUT = previous
    if hits:
        raise ValueError("benchmark hit")
    flags = collision_index(data, EXAMPLES["en"] + EXAMPLES["da"])
    result = {
        "training_ready": False,
        "packets_sha256": file_hash(path),
        "tokens_sha256": token_hash,
        "tokenizer_sha256": file_hash(Path(info["tokenizer_path"])),
        "template_sha256": file_hash(Path(info["chat_template_path"])),
        "overlap": len(hits),
        "review": flags,
        "targets": details,
        "tokens": len(buf),
        "labels": sum(r[-1] for r in details),
    }
    immutable(ROOT / (edition + "-render.json"), result)
    print(len(details), len(buf), result["labels"], flags)
    return result


if __name__ == "__main__":
    render(EDITION, list(build()))
