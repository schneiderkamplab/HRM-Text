"""Apply source-aware exclusions to broken reasoning delimiters and pin the ledger."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.dfm16_v7.census import LOG
from scripts.dfm16_v11.screen import P, Q, S, load, rows, writable

# Explicit examples discussing syntax, code extracting tags, or format instructions.
LITERAL = {104264499, 121835709, 67736276, 50139271, 49752253, 192146634, 13047541}


def resolved_parent():
    held = load(P, "holds").copy()
    old = {
        int(r["k"]): n
        for n, r in enumerate(held)
        if r["reason"] == b"unresolved_source"
    }
    for record in json.loads((Q / "provenance.json").read_text()):
        row = held[old.pop(record["k"])]
        if (row["i"], row["u"]) != (record["i"], record["u"]) or not record[
            "source_exact"
        ]:
            raise ValueError("identity")
        row["row"] = record["row"]
        row["turn"] = 2
        row["reason"] = (
            b"reasoning_target" if record["sample_complete"] else b"truncated_answer"
        )
    if old:
        raise ValueError("unresolved")
    return held


def exclusions():
    flags = {k: (i, u) for i, u, k in rows(P / "flags.jsonl")}
    old = load(P, "holds")
    resolved = {
        r["k"]
        for r in json.loads((Q / "provenance.json").read_text())
        if r["source_exact"]
    }
    if resolved != set(old[old["reason"] == b"unresolved_source"]["k"]):
        raise ValueError("unresolved")
    records = []
    lookup = {}
    literal = set()
    for k, i, raw, p, t in rows(Q / "boundaries.jsonl"):
        if not any(z in p + t for z in ("inspect", "orphan")):
            continue
        if k in LITERAL or S[i]["source"].startswith("scientific_summaries_repaired"):
            literal.add(k)
            continue
        if k in flags:
            src, u = flags[k]
            if i != src:
                raise ValueError("source")
        else:
            if i not in lookup:
                lookup[i] = load(Path(S[i]["path"]), "resp_start")
            loc = lookup[i]
            offset = raw - S[i]["start"]
            u = int(loc.searchsorted(offset))
            if u >= len(loc) or loc[u] != offset:
                raise ValueError(("ordinal", i, k))
        reason = "reasoning_prompt" if t in ("balanced", "none") else "reasoning_target"
        records.append((k, i, u, -1, -1, reason))
    if not LITERAL <= literal or len(literal) != 24 or len(records) != 5581:
        raise ValueError("markup coverage")
    return np.array(records, dtype=old.dtype)


if __name__ == "__main__":
    writable()
    extra = exclusions()
    print(Counter(extra["reason"]))
    print(load(LOG / "eligibility", "counts")[extra["k"]].sum(axis=0))
