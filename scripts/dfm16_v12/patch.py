"""Validate provisional candidates against v11 identities and decontamination."""

import fcntl
import json
import sys
from array import array
from collections import Counter

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v9 import judge, loader
from scripts.dfm16_v12 import duplicates, numeric
from scripts.dfm16_v12.pool import Q, parent, rows
from scripts.dfm16_v12.quality import requests
from scripts.dfm16_v12.unique import LOG, OUT, P, load


def eligible(root, full):
    blocked = {
        int(r["k"])
        for r in load(P, "holds")
        if r["reason"] in (b"role_boundary", b"key", b"null_wire")
    }
    rejected = set()
    votes = {}
    if full:
        for s, m, kind, h, v in rows(Q / "reviews.jsonl"):
            key = tuple(s), m
            if key in votes or kind != "quality":
                raise ValueError("review")
            votes[key] = h, v
        if len(votes) != 493980:
            raise ValueError("incomplete")
        prior = Counter(
            tuple(s)
            for s, m, i, h, v in rows(parent / "assignment-reviews.jsonl")
            if i == 0 and v == "reject"
        )
        if len(votes) != 2 * sum(
            json.loads((Q / "bindings.json").read_text()).values()
        ):
            raise ValueError("pool")
    accepted = {r[4] for r in rows(parent / "binding-candidates.jsonl")}
    sources = [parent / "bindings.jsonl"] + ([Q / "bindings.jsonl"] if full else [])
    tally = Counter()
    selected = set()
    with (root / "decisions.jsonl").open("w") as ledger:
        for source in sources:
            for r in rows(source):
                status = "held"
                if source == sources[0]:
                    if full and r[3] == "ok" and tuple(r[:3]) in revisit:
                        continue
                    if r[4] in accepted:
                        status = "eligible"
                else:
                    results = []
                    for (s, m, kind, h), req in requests([(r[:3], r[8], r[9])]):
                        old, v = votes.pop((tuple(s), m))
                        if old != h:
                            raise ValueError("request")
                        results.append(v)
                    if prior[tuple(r[:3])] == 2:
                        status = "prior_rejection"
                    elif results == ["accept", "accept"]:
                        status = "eligible"
                    else:
                        status = "quality_hold"
                if r[4] in blocked:
                    status = "prior_wire_hold"
                if status == "eligible":
                    status, proof = numeric.check(r)
                else:
                    proof = []
                if status == "supported":
                    selected.add(r[4])
                else:
                    rejected.add(judge.digest([r[8], r[9]]))
                tally[r[3], status] += 1
                print(json.dumps([r[4], r[3], status, proof]), file=ledger)
    if votes:
        raise ValueError("unused")
    print(tally, flush=True)
    with (root / "selected.jsonl").open("w") as out:
        for source in [parent / "binding-candidates.jsonl", *sources[1:]]:
            for r in rows(source):
                if r[4] not in selected:
                    continue
                selected.remove(r[4])
                if any(
                    judge.digest([r[8][: j + 1], r[9]]) in rejected
                    for j, m in enumerate(r[8])
                    if m["role"] == "assistant"
                ):
                    continue
                print(json.dumps(r), file=out)
    if selected:
        raise ValueError("selection")


def patch(root, full):
    global revisit
    revisit = {
        tuple(s)
        for s, k, v, a, status in rows(parent / "resolved.jsonl")
        if status in ("numeric_review", "disputed", "multiple")
    }
    root.mkdir(exist_ok=True)
    eligible(root, full)
    duplicates.Q = root
    duplicates.audit("selected.jsonl", "duplicates.json")
    seen = {h for k, h in json.loads((root / "duplicates.json").read_text())["matches"]}
    seen.update(
        duplicates.digest(r[6], r[7]).hex() for r in rows(parent / "pilot.jsonl")
    )
    holds = {
        k: (i, u, row, j, reason)
        for k, i, u, row, j, reason in load(P, "holds").tolist()
    }
    counts = load(LOG / "eligibility", "counts")
    buf = array("i")
    coords = []
    with (root / "unique.jsonl").open("w") as out:
        for i, row, j, reason, k, u, p, t, ms, tools in rows(root / "selected.jsonl"):
            h = duplicates.digest(p, t).hex()
            duplicate = h in seen
            print(json.dumps([k, duplicate]), file=out)
            if duplicate:
                continue
            seen.add(h)
            if holds.pop(k) != (
                i,
                u,
                row,
                j,
                b"missing_call_ids" if i in (5532, 5533) else b"missing_result",
            ) or not np.all(counts[k] == 1):
                raise ValueError(("identity", k))
            if (
                len(p) + len(t) > 4097
                or not t
                or any(x in t for x in (46, 47, 51, 105))
                or 50 in t[:-1]
                or p.count(51) < 2
            ):
                raise ValueError("mask")
            coords.append([k, i, u, row, j, len(buf), len(p), len(t)])
            buf.extend(p + t)
    journal = Q / "reviews.jsonl" if full else parent / "assignment-reviews.jsonl"
    link = root / "semantic.jsonl"
    if not link.exists():
        link.symlink_to(journal.resolve())
    if not link.samefile(journal):
        raise ValueError("journal")
    out = root / f"patch-{sum(1 for _ in link.open())}"
    out.mkdir(exist_ok=True)
    np.save(out / "tokens.suffix.npy", np.asarray(buf, dtype="<i4"))
    np.save(out / "rows.npy", np.asarray(coords, dtype="i8"))
    admit.OUT = out
    hits = admit.scan()
    if hits:
        raise ValueError(("overlap", len(hits)))
    loader.Q = root
    loader.PARENT = OUT
    loader.main()
    report = {
        "rows": len(coords),
        "tokens": len(buf),
        "labels": sum(r[-1] for r in coords),
        "overlap": 0,
        "training_ready": False,
    }
    (root / "receipt.json").write_text(json.dumps(report))
    print(report)


if __name__ == "__main__":
    full = "--full" in sys.argv
    if full:
        with (Q / "reviews.jsonl").open() as journal:
            fcntl.flock(journal, fcntl.LOCK_SH)
            patch(Q / "combined", True)
    else:
        patch(Q / "initial", False)
