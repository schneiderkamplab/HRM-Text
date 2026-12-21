"""Reconcile both models' diagnostic votes against the independent exclusions."""

from collections import Counter
from unittest.mock import patch

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.expansion import exclude, triage
from scripts.dfm16_v13.expansion.index import OUT


def reconcile(data, votes, exclusions):
    queue = []
    counts = Counter()
    held = {r["id"] for r in exclusions}
    for i, p in enumerate(data):
        key = p["id"]
        pair = [votes[key, model] for model in verify.MODELS]
        if any(v not in ("accept", "reject", None) for v in pair):
            raise ValueError("vote")
        outcome = "/".join(v or "unresolved" for v in pair)
        state = "excluded" if key in held else "retained"
        counts[state + ":" + outcome] += 1
        if state == "excluded" or pair != ["accept", "accept"]:
            queue.append({"id": key, "packet": i, "votes": pair, "state": state})
    outside = held.difference(p["id"] for p in data)
    return queue, dict(counts), sorted(outside)


def main():
    data = triage.build()
    exclusions = exclude.build(exclude.expanded)
    if (
        list(rows(OUT / "packets.jsonl")) != data
        or list(rows(OUT / "exclusions-02.jsonl")) != exclusions
    ):
        raise ValueError("context drift")
    pins = {k: file_hash(OUT / k) for k in ("packets.jsonl", "exclusions-02.jsonl")}
    votes = {}
    with patch.object(verify, "ROOT", OUT):
        for model in verify.MODELS:
            votes.update(
                verify.verify_batch(
                    "context", model, triage.PROMPT, triage.items(data), pins
                )
            )
    queue, counts, outside = reconcile(data, votes, exclusions)
    immutable_rows(OUT / "context-queue.jsonl", queue)
    pins["context-queue.jsonl"] = file_hash(OUT / "context-queue.jsonl")
    report = {
        "models": list(verify.MODELS),
        "counts": counts,
        "additional_family_exclusions": outside,
        "pending": sum(p["state"] == "retained" for p in queue),
        "pins": pins,
        "automatic_removals": 0,
    }
    immutable(OUT / "context-report.json", report)
    print(counts, report["pending"], len(outside))


if __name__ == "__main__":
    main()
