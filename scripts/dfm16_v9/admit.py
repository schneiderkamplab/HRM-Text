"""Validate the review journal and prepare a versioned, local-only patch."""

import json
from collections import Counter, defaultdict

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.finish import sha, write
from scripts.dfm16_v8.recover import OUT as PARENT
from scripts.dfm16_v9.prepare import LOG, V8, load
from scripts.dfm16_v9.semantic import MODELS, Q, records, requests


def classify(items, journal):
    eligible = {(tuple(s), m): h for (s, m, t, h), _ in requests(items)}
    decisions = defaultdict(dict)
    for s, m, t, h, v in journal:
        if t != "full" or eligible.get((tuple(s), m)) != h or m in decisions[tuple(s)]:
            raise ValueError("stale or duplicate review")
        decisions[tuple(s)][m] = v
    status = {}
    for record in items:
        key = tuple(record[:3])
        d = decisions[key]
        if (key, MODELS[0]) not in eligible:
            reason = "filtered"
        elif len(d) != 2:
            reason = "incomplete"
        elif all(d[m] == "accept" for m in MODELS):
            reason = "approved"
        else:
            reason = "rejected"
        status[key] = reason
    return status, len(eligible) - len(journal)


def main():
    items = records()
    journal = list(map(json.loads, (Q / "semantic.jsonl").open()))
    status, missing = classify(items, journal)
    out = Q / f"patch-{len(journal)}"
    out.mkdir(exist_ok=True)
    valid = {(i, row, j + 2) for i, row, j in status if status[i, row, j] == "approved"}
    held = {
        (int(r["i"]), int(r["row"]), int(r["turn"])): (int(r["k"]), int(r["u"]))
        for r in load(V8, "holds")
        if r["i"] in (5532, 5533)
    }
    counts = load(LOG / "eligibility", "counts")
    buf = []
    coords = []
    for i, row, j, _, k, u, p, t, ms, tools in items:
        if (i, row, j + 2) not in valid:
            continue
        if held.get((i, row, j + 2)) != (k, u) or not np.all(counts[k] == 1):
            raise ValueError("eligibility")
        if (
            len(p) + len(t) > 4097
            or any(v in t for v in (46, 47, 51, 105))
            or 50 in t[:-1]
            or p.count(51) < 2
        ):
            raise ValueError("mask")
        coords.append([k, i, u, row, j + 2, len(buf), len(p), len(t)])
        buf.extend(p + t)
    if not coords or len(coords) != len(valid):
        raise ValueError("coverage")
    np.save(out / "tokens.suffix.npy", np.array(buf, dtype="<i4"))
    admit.OUT = out
    if admit.scan():
        raise ValueError("overlap")
    np.save(out / "rows.npy", np.array(coords, dtype="i8"))
    summary = {
        "parent": sha(PARENT / "validated.json"),
        "semantic_requests": len(journal),
        "pending": missing,
        "status": dict(Counter(status.values())),
        "rows": len(coords),
        "tokens": len(buf),
        "labels": sum(r[-1] for r in coords),
        "mask_checks": True,
        "training_ready": False,
    }
    write(out / "receipt.json", summary)
    print(summary)


if __name__ == "__main__":
    from scripts.dfm16_v9.judge import writable

    writable()
    main()
