"""Blind review and exact source replay for deterministic tool recoveries."""

import re
from collections import Counter
from pathlib import Path

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import replay
from scripts.dfm16_v12.screened_patch import compact, publish
from scripts.dfm16_v12.tool_readback import check_span
from scripts.dfm16_v12.trial_inputs import verify_subset
from scripts.dfm16_v13.expansion.tools import COMBINED, LIVE, OUT, PATCH, SOURCE, valid

NOTES = Path(__file__).with_name("tool_notes.tsv")


def supported(p):
    a = p["answer"]
    if not a or not a.strip():
        return False
    q = p["request"]
    for c, r in zip(p["calls"], p["results"], strict=True):
        for v in c["arguments"].values():
            if type(v) == bool:
                continue
            if re.sub(r"\s", "", str(v)) not in re.sub(r"\s", "", q):
                return False
        target = r
        while isinstance(target, dict) and len(target) == 1:
            target = next(iter(target.values()))
        if type(target) == bool:
            continue
        if re.sub(r"\s", "", str(target)) not in re.sub(r"\s", "", a):
            return False
    return True


def read():
    proof = load(OUT / "pool.json")
    if (
        any(file_hash(Path(f)) != h for f, h in proof["pins"].items())
        or file_hash(OUT / "blind.jsonl")
        != "144e69c19a78007744d9c6c1a22eac10055f2c0ff2e08e1c388d81f447db708c"
    ):
        raise ValueError("tool source drift")
    pool = list(rows(OUT / "pool.jsonl"))
    notes = NOTES.read_text().splitlines()
    tally = Counter()
    keep = {}
    seen = set()
    for i, (p, b) in enumerate(zip(pool, rows(OUT / "blind.jsonl"), strict=True)):
        if b != {
            "calls": p["calls"],
            "results": p["results"],
            "request": p["messages"][1]["content"],
            "answer": p["messages"][4]["content"],
        }:
            raise ValueError("blind mismatch")
        if not all(
            valid(c, r, p["tools"])
            for c, r in zip(p["calls"], p["results"], strict=True)
        ):
            raise ValueError("numeric mismatch")
        ok = supported(b)
        if ok:
            tally["eligible"] += 1
        if i >= len(notes):
            continue
        index, status, reason = notes[i].split("\t")
        if int(index) != i or status not in ("clear", "hold", "inspect") or not reason:
            raise ValueError("notes")
        tally["passing_" + status if ok else "held_" + status] += 1
        signature = digest(
            [(c["name"].split(".")[-1], c["arguments"]) for c in b["calls"]]
        )
        if ok and status == "clear" and signature not in seen:
            seen.add(signature)
            keep[p["id"]] = p
    if len(notes) < 35 or len(notes) > len(pool):
        raise ValueError("notes length")
    return keep, tally


def main():
    keep, tally = read()
    print(len(keep), tally, flush=True)
    data = np.load(SOURCE / "rows.npy", "r")
    tokens = np.load(SOURCE / "tokens.suffix.npy", "r")
    current = set(np.load(LIVE / "rows.npy")[:, 0])
    if set(keep) & current:
        raise ValueError("already restored")
    replay.init()
    selected = []
    for i, row in enumerate(data):
        k = int(row[0])
        if k not in keep:
            continue
        p = keep[k]
        record = replay.prep.prepare(
            [p["coord"], p["messages"], p["tools"], [[p["calls"], p["results"]]]]
        )
        check_span(record, row, tokens)
        if record[8][-1].get("tool_calls") or not record[8][-1]["content"]:
            raise ValueError("incomplete")
        selected.append({"patch_index": i, "id": k})
    if len(selected) != len(keep):
        raise ValueError("coverage")
    subset, packed = compact(
        data,
        tokens,
        selected,
        [
            {
                "id": int(k),
                "exposure": "unflagged" if k in keep else "excluded",
                "flagged_prefixes": [],
            }
            for k in data[:, 0]
        ],
    )
    verify_subset(data, tokens, subset, packed, [r["patch_index"] for r in selected])
    immutable_rows(OUT / "reviewed.jsonl", list(keep.values()))
    immutable(
        OUT / "screen.json",
        {
            "training_ready": False,
            "counts": tally,
            "notes": file_hash(NOTES),
            "source": file_hash(OUT / "pool.json"),
            "kept": file_hash(OUT / "reviewed.jsonl"),
        },
    )
    link = OUT / "semantic.jsonl"
    if not link.exists():
        link.symlink_to((COMBINED / "semantic.jsonl").resolve())
    publish(
        OUT,
        OUT / "verified",
        PATCH,
        subset,
        packed,
        {"selection": file_hash(OUT / "screen.json")},
    )


if __name__ == "__main__":
    main()
