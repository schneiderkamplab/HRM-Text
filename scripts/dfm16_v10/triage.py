"""Reconcile v9 holds with per-target evidence and the converter snapshot."""

import json
import os
from collections import Counter, defaultdict

import numpy as np

from scripts.dfm16_v7.census import LOG, V, load
from scripts.dfm16_v7.source import S
from scripts.dfm16_v8.recover import LEGACY, NEM
from scripts.dfm16_v8.recover import Q as V8

P = V.parent / "v9"
TAG = os.environ.get("DFM16_V10_REPLAY", "")
if (TAG and not TAG.isalnum()) or V.name != "v7" or V8.name != "v8":
    raise ValueError("use frozen parents and an alphanumeric replay tag")
SUFFIX = "_" + TAG if TAG else ""
Q = V.parent / ("v10-audit" + SUFFIX)


def writable():
    if (Q / "SHA256SUMS").exists() or (
        P.parent / ("sampled_dfm16_v10" + SUFFIX) / "metadata.json"
    ).exists():
        raise ValueError("frozen audit")


def rows(p):
    with p.open() as f:
        yield from map(json.loads, f)


def reconcile():
    held = {
        k: (i, u, row, j, r.decode())
        for k, i, u, row, j, r in load(P, "holds").tolist()
    }
    if len(held) != 921880:
        raise ValueError("unexpected parent")
    reasons = {}
    for k, i, u, j, c, r in rows(V / "is.jsonl"):
        if k in held:
            reasons[k] = r
    causes = {}
    for part in sorted((V8 / "parts").glob("*.jsonl")):
        for k, i, u, row, j, r, *_ in rows(part):
            if r not in ("unchanged", "typed", "later_turn") and i in (*LEGACY, *NEM):
                causes.setdefault((i, row), r)
            if k in held:
                if held[k][:2] != (i, u) or r in ("typed", "unchanged"):
                    raise ValueError(k)
                reasons[k] = r
    counts = defaultdict(Counter)
    with (Q / "holds.jsonl").open("w") as out:
        for k, (i, u, row, j, r) in sorted(held.items()):
            group = (
                "dolci"
                if i in LEGACY
                else "nemotron"
                if i in NEM
                else "icelandic"
                if "hafsteinn" in S[i]["source"]
                else "other"
            )
            reason = reasons.get(k, "v7/" + r)
            if reason == "later_turn":
                reason += "/" + causes[i, row]
            counts[group][reason] += 1
            print(json.dumps([k, i, u, row, j, group, reason]), file=out)
    return counts


def flags():
    snapshot = list(rows(P / "flags.jsonl"))
    live = snapshot if TAG else list(rows(LOG / "store-v1/required-errors.jsonl"))
    if sorted(snapshot) != sorted(live) or len({k for i, u, k in snapshot}) != len(
        snapshot
    ):
        raise ValueError("ledger changed")
    held = set(load(P, "holds")["k"].tolist())
    edited = set(load(P, "changes")[:, 0].tolist())
    targets = load(V, "targets")
    ids = np.isin(targets[:, 0], [k for i, u, k in snapshot])
    native = {
        int(k): (int(i), int(b))
        for (k, i, x), b in zip(targets[ids], load(V, "boundary")[ids], strict=True)
    }
    counts = defaultdict(Counter)
    with (Q / "flag-states.jsonl").open("w") as out:
        for i, u, k in snapshot:
            src, b = native.get(k, (i, None))
            if src != i:
                raise ValueError(k)
            state = (
                "held"
                if k in held
                else "edited"
                if k in edited
                else "no_marker"
                if b is None
                else "boundary_" + str(b)
            )
            counts[S[i]["source"]][state] += 1
            print(json.dumps([i, u, k, state, b]), file=out)
    return counts


if __name__ == "__main__":
    writable()
    Q.mkdir(exist_ok=True)
    for name, fn in [("flags", flags), ("holds", reconcile)]:
        result = fn()
        (Q / (name + ".json")).write_text(json.dumps(result, indent=2, sort_keys=True))
        print(name, sum(result.values(), Counter()).most_common(15), flush=True)
