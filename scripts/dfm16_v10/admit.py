"""Build the Icelandic patch and list newly excluded converter identities."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.census import BASE
from scripts.dfm16_v7.finish import sha, write
from scripts.dfm16_v9 import loader
from scripts.dfm16_v10.review import items, select
from scripts.dfm16_v10.toolmind import family
from scripts.dfm16_v10.triage import LOG, SUFFIX, V8, P, Q, V, load, rows

PARENT = P.parent / "sampled_dfm16_v9"
OUT = P.parent / ("sampled_dfm16_v10" + SUFFIX)


def exclusions():
    flags = {
        (i, u, k): b
        for i, u, k, s, b in rows(Q / "flag-states.jsonl")
        if family(i) and s.startswith("boundary_")
    }
    excluded = []
    for i, u, k, b, row, j, s in rows(Q / "structured.jsonl"):
        if flags.pop((i, u, k)) != b:
            raise ValueError("boundary")
        if s != "exact" or b not in (0, 2):
            excluded.append(
                (k, i, u, row, j, family(i) + "_" + ("prefix" if s == "exact" else s))
            )
    if flags:
        raise ValueError("missing structured checks")
    base = load(BASE, "tokens.base")
    keys = load(LOG / "eligibility", "keys")
    residual = {
        (i, u, k)
        for i, u, k, s, b in rows(Q / "flag-states.jsonl")
        if not family(i) and s == "boundary_0"
    }
    exact = {
        (v[0], v[1], int(k))
        for k, v in json.loads((V / "audit.json").read_text()).items()
        if v[-1] == "exact"
    }
    residual -= exact
    residual.difference_update(
        (i, u, k)
        for k, i, u, row, j, idx, loc, n, y in load(V8, "recovered")
        if loc < 0
    )
    residual.difference_update(
        (i, u, k) for k, i, u, j, c, r in rows(V / "is.jsonl") if not r
    )
    if residual:
        raise ValueError("unaccounted native targets")
    for i, u, k, s, b in rows(Q / "flag-states.jsonl"):
        if s != "no_marker":
            continue
        _a, _n, x, y = keys[k]
        if x + y > len(base):
            raise ValueError("not base")
        if base[x + y - 2 : x + y].tolist() != [106, 107]:
            excluded.append((k, i, u, -1, -1, "truncated_answer"))
    return np.array(excluded, dtype=load(P, "holds").dtype)


def patch():
    if (OUT / "metadata.json").exists():
        raise ValueError("existing sample")
    if json.loads((Q / "duplicates.json").read_text()) != {
        "checked": 521211,
        "matches": [],
    }:
        raise ValueError("duplicate or incomplete audit")
    chosen = select(items())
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
    from scripts.dfm16_v10.triage import writable

    writable()
    patch()
