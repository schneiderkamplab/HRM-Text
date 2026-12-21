"""Build the multi-round patch and list newly excluded converter identities."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.census import LOG
from scripts.dfm16_v7.finish import sha, write
from scripts.dfm16_v9 import loader
from scripts.dfm16_v11.exclude import exclusions
from scripts.dfm16_v11.policy import admitted, dispositions
from scripts.dfm16_v11.screen import PARENT, P, Q, load, rows, writable


def patch():
    writable()
    chosen, decisions = admitted()
    write(Q / "dispositions.json", dispositions(decisions))
    write(Q / "decisions.json", decisions)
    out = Q / f"patch-{sum(1 for _ in rows(Q / 'semantic.jsonl'))}"
    out.mkdir(exist_ok=True)
    held = {k: (i, u, row, j) for k, i, u, row, j, _ in load(P, "holds").tolist()}
    counts = load(LOG / "eligibility", "counts")
    buf = []
    coords = []
    seen = set()
    for i, row, j, _, k, u, p, t, ms, tools in chosen:
        if held.pop(k) != (i, u, row, j) or not np.all(counts[k] == 1):
            raise ValueError("eligibility")
        if (
            len(p) + len(t) > 4097
            or any(v in t for v in (46, 47, 51, 105))
            or 50 in t[:-1]
            or p.count(51) < 2
        ):
            raise ValueError("mask")
        key = (tuple(p), tuple(t))
        if key in seen:
            continue
        seen.add(key)
        coords.append([k, i, u, row, j, len(buf), len(p), len(t)])
        buf.extend(p + t)
    if not coords:
        raise ValueError("empty")
    np.save(out / "tokens.suffix.npy", np.array(buf, dtype="<i4"))
    admit.OUT = out
    if admit.scan():
        raise ValueError("overlap")
    np.save(out / "rows.npy", np.array(coords, dtype="i8"))
    extra = exclusions()
    np.save(Q / "additional.npy", extra)
    report = {
        "parent": sha(PARENT / "validated.json"),
        "pending": 0,
        "approved": len(chosen),
        "rows": len(coords),
        "tokens": len(buf),
        "labels": sum(r[-1] for r in coords),
        "exclusions": Counter(r.decode() for r in extra["reason"]),
        "training_ready": False,
    }
    write(out / "receipt.json", report)
    print(json.dumps(report), flush=True)
    loader.Q = Q
    loader.PARENT = PARENT
    loader.main()


if __name__ == "__main__":
    patch()
