"""Reconcile per-turn dispositions with all prior source and review decisions."""

import json
from collections import Counter

from scripts.dfm16_v7.finish import read
from scripts.dfm16_v9.judge import digest
from scripts.dfm16_v11 import calibrate
from scripts.dfm16_v11.review import items, select
from scripts.dfm16_v11.screen import P, Q, load, rows


def admitted():
    if read(Q / "duplicates.json") != {
        "checked": 8775381,
        "distinct": 15282,
        "matches": [],
    }:
        raise ValueError("duplicate audit")
    reference = calibrate.validate(list(calibrate.controls()))
    if json.loads(json.dumps(reference)) != read(Q / "calibration.json"):
        raise ValueError("controls")
    records = items()
    approved = select(records)
    accepted = {r[4] for r in approved}
    decisions = {r[4]: "review_failed" for r in records}
    oversized = {
        key[3]
        for key, raw, tools, bs in rows(Q / "candidates.jsonl")
        if any(len(f) > max(reference["sizes"]) for f, y in bs)
    }
    denied = {
        digest([r[8], r[9]])
        for r in records
        if r[4] not in accepted or r[4] in oversized
    }
    valid = []
    for r in approved:
        _i, _row, _j, _, k, _u, _p, _t, ms, tools = r
        if k in oversized:
            decisions[k] = "outside_controls"
        elif any(
            digest([ms[: n + 1], tools]) in denied
            for n, m in enumerate(ms[:-1])
            if m["role"] == "assistant"
        ):
            decisions[k] = "earlier_rejection"
        else:
            decisions[k] = "approved"
            valid.append(r)
    if len(decisions) != 15282 or len(valid) != len({r[4] for r in valid}):
        raise ValueError("target coverage")
    return valid, decisions


def dispositions(decisions):
    prepared = {tuple(r[:3]): r[3] for r in rows(Q / "prepared.jsonl")}
    pending = {k: (i, u, row, j) for k, i, u, row, j, r in load(P, "holds").tolist()}
    result = Counter()
    for (i, row, j, k, u), reason in rows(Q / "screen.jsonl"):
        if pending.pop(k) != (i, u, row, j):
            raise ValueError("parent")
        if reason == "candidate":
            reason = prepared.pop((i, row, j))
            if reason == "ok":
                reason = decisions[k]
        result[reason] += 1
    if prepared or sum(result.values()) != 732132:
        raise ValueError("source screen")
    return result
