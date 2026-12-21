"""Prepare blinded DFM12 review packets. No admission decisions."""

import gzip
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from dfm12.io import file_hash
from dfm12.io import load as metadata
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v5.audit import RULES, SYN, D, read
from scripts.dfm16_v6.compact import Q, V, load
from scripts.dfm16_v6.generate import rows

OUT = V.parent / "v12/residual-01"


def collect():
    held = {r["id"]: r for r in rows(D / "unresolved.jsonl")}
    for r in rows(V / "admitted.jsonl"):
        if r["id"] in held and held.pop(r["id"])["start"] != r["start"]:
            raise ValueError("changed coordinates")
    previous = {r["id"] for r in read("synthetic-screen")}
    revisit = []
    for r in rows(D / "sample.jsonl"):
        previous.add(r["id"])
        if r["id"] in held:
            revisit.append(dict(r, group="held", standard=RULES[r["language"]]))
    if (
        len(held) != 1322
        or {r["id"] for r in revisit} != set(held)
        or len(revisit) != 1322
    ):
        raise ValueError("held coverage")
    immutable_rows(OUT / "held.jsonl", revisit)
    blocked = (
        (load(D, "policy") != 0)
        | (load(Q, "withdraw") != 0)
        | load(V, "strict-targets")
        | load(V, "overlap")
    )
    groups = defaultdict(list)
    for r in read("conversation-map"):
        group = groups[r["language"], r["task"]]
        if r["id"] not in previous and not blocked[r["start"] : r["end"]].any():
            group.append((r["index"], r["id"]))
    if len(groups) != 114 or {lang for lang, task in groups} != set(RULES):
        raise ValueError("missing language/task")
    fresh, counts, pins = [], {}, {}
    for (lang, task), group in sorted(groups.items()):
        name = f"{lang}.{task}"
        chosen = dict(
            random.Random("v12-01/" + name).sample(group, min(100, len(group)))
        )
        counts[name] = {"pool": len(group), "selected": len(chosen)}
        path = Path(metadata(SYN / (name + ".json"))["train"])
        pins[str(path)] = file_hash(path)
        with gzip.open(path) as f:
            for index, line in enumerate(f):
                if index in chosen:
                    r = json.loads(line)
                    if r["id"] != chosen.pop(index) or r["id"] in previous:
                        raise ValueError("source mismatch")
                    previous.add(r["id"])
                    fresh.append(
                        {
                            "id": r["id"],
                            "language": lang,
                            "task": task,
                            "index": index,
                            "messages": r["messages"],
                            "standard": RULES[lang],
                            "group": "fresh",
                        }
                    )
                if not chosen:
                    break
        if chosen:
            raise ValueError("missing rows")
    immutable_rows(OUT / "fresh.jsonl", fresh)
    immutable(
        OUT / "intake.json",
        {
            "training_ready": False,
            "counts": counts,
            "inputs": pins,
            "held": Counter(r["language"] for r in revisit),
            "outputs": {
                p.name: file_hash(p) for p in (OUT / "fresh.jsonl", OUT / "held.jsonl")
            },
        },
    )


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    collect()
