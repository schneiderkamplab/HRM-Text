"""Cross-check blind reading packets and all model uncertainties against v4."""

import hashlib
import json
from collections import Counter

import numpy as np

from scripts.dfm16_validation.report import OUT, ROOT, read, rows


def check():
    lookup = json.loads((OUT / "lookup.json").read_text())
    actual = set()
    for path in (OUT / "blind").glob("*.jsonl"):
        for row in map(json.loads, path.open()):
            key = row["key"]
            source = lookup[key]
            if (
                key in actual
                or source["language"] != row["language"]
                or row["language"] != path.stem
            ):
                raise ValueError(key)
            if (
                set(row) != {"key", "language", "example", "judgment", "evidence"}
                or row["judgment"] is not None
                or row["evidence"] is not None
            ):
                raise ValueError(key)
            if (
                key
                != hashlib.sha256(
                    json.dumps(
                        [source["task"], source["source_id"], row["example"]],
                        sort_keys=True,
                    ).encode()
                ).hexdigest()[:24]
            ):
                raise ValueError(key)
            actual.add(key)
    if actual != set(lookup):
        raise ValueError("incomplete")
    evidence = list(rows("review"))
    packet_keys = {(r["task"], r["source_id"]) for r in lookup.values()}
    mapping = {
        "dala": "sentence",
        "synthetic": "dialogue",
        "prior": "target",
        "edit": "revision",
        "phrase_nn": "dialogue",
    }
    if packet_keys != {
        (mapping[r["group"]], r["id"]) for r in evidence if r["group"] in mapping
    }:
        raise ValueError("packet coverage")
    disputed = set()
    for r in read("predictions"):
        expected = "accept" if r["source"].endswith("/1") else "reject"
        if any(v != expected for v in r["verdicts"]):
            disputed.add(r["id"])
    disputed.update(
        r["id"]
        for r in read("corrections")
        if any(v != "accept" for v in r["verdicts"])
    )
    if disputed != {k for t, k in packet_keys if t == "sentence"}:
        raise ValueError("DaLA")
    synthetic = {
        r["id"]
        for r in read("synthetic-screen")
        if r["stratum"].startswith("fo/") or "reject" in r["decisions"]
    }
    if synthetic != {r["id"] for r in evidence if r["group"] == "synthetic"}:
        raise ValueError("synthetic")
    policy = np.load(ROOT / "policy.npy", "r")
    risks = {r["id"] for r in rows("retained-risks")}
    pending = risks.copy()
    for r in read("conversation-map"):
        if r["id"] in pending:
            if np.any(policy[r["start"] : r["end"]]):
                raise ValueError(r["id"])
            pending.remove(r["id"])
    for k in pending:
        if int(k) not in disputed or policy[int(k)]:
            raise ValueError(k)
    print(len(actual), len(risks), Counter(r["task"] for r in lookup.values()))


if __name__ == "__main__":
    check()
