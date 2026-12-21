"""Review reconstructed Icelandic pairs and full conversations with both judges."""

import asyncio
from collections import Counter

from scripts.dfm16_v9 import decision, judge, semantic
from scripts.dfm16_v9.admit import classify
from scripts.dfm16_v10.triage import Q, rows


def items():
    return [r for r in rows(Q / "prepared.jsonl") if r[3] == "ok"]


def select(records, live=False):
    judge.Q = decision.Q = Q
    keys = {tuple(r[:3] + [r[4]]) for r in records}
    pairs = [p for p in rows(Q / "pairs.jsonl") if tuple(p[0]) in keys]
    if len(pairs) != len(records) or len(keys) != len(records):
        raise ValueError("coverage")
    if live:
        asyncio.run(judge.run("pair-review", pairs))
    votes = decision.assess("pair-review", pairs)
    chosen = [
        r for r in records if decision.accepted(votes[tuple(r[:3] + [r[4]])], "direct")
    ]
    print("accepted pairs", len(chosen), flush=True)
    if live:
        asyncio.run(judge.run("semantic", chosen, semantic.requests))
    status, pending = classify(chosen, list(rows(Q / "semantic.jsonl")))
    if pending:
        raise ValueError("incomplete")
    print(Counter(status.values()), flush=True)
    return [r for r in chosen if status[tuple(r[:3])] == "approved"]


if __name__ == "__main__":
    from scripts.dfm16_v10.triage import writable

    writable()
    select(items(), True)
