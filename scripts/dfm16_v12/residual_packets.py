"""Blind a balanced diagnostic sample from the highest double-rejection groups."""

from collections import defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import group, retained_votes
from scripts.dfm16_v12.residual import OUT
from scripts.dfm16_v12.story_sources import MODELS


def select(groups, votes, size=4):
    buckets = defaultdict(list)
    for key, label in groups.items():
        if label.startswith("fresh/"):
            buckets[label, tuple(v[key] for v in votes)].append(key)
    reject = ("reject", "reject")
    labels = sorted(
        {label for label, _ in buckets},
        key=lambda label: (-len(buckets[label, reject]), label),
    )[:3]
    chosen = []
    for label in labels:
        for outcome in [reject, ("accept", "accept")]:
            pool = buckets[label, outcome]
            if len(pool) < size:
                raise ValueError("insufficient controls")
            chosen.extend(sorted(pool, key=lambda k: digest(["pick", k]))[:size])
    return sorted(chosen, key=lambda k: digest(["blind", k]))


def main():
    report = OUT / "reconciled-comparison.json"
    proof = load(report)
    if list(MODELS) != proof["models"] or any(
        file_hash(OUT / name) != sha for name, sha in proof["sha256"].items()
    ):
        raise ValueError("comparison drift")
    groups = {}
    packets = {}
    for name in ("held", "fresh"):
        for r in rows(OUT / f"{name}.jsonl"):
            key, label = group(name, r)
            if key in groups:
                raise ValueError("duplicate")
            groups[key] = label
            packets[key] = r
    votes = retained_votes(OUT, groups, [OUT / f"{m}.jsonl" for m in MODELS])
    for r in rows(OUT / "formatted.jsonl"):
        if packets[r["id"]] | {"messages": r["messages"]} != r:
            raise ValueError("correction drift")
        packets[r["id"]] = r
    positions = {r["id"]: r for r in rows(OUT / "v11-reconciled.jsonl")}
    blind, keys = [], []
    for i, key in enumerate(select(groups, votes)):
        p = packets[key]
        packet = {k: p[k] for k in ("language", "task", "messages")}
        blind.append(packet)
        keys.append(
            dict(
                index=i,
                sha256=digest(packet),
                votes=[v[key] for v in votes],
                **positions[key],
            )
        )
    paths = [OUT / f"diagnostic-{name}.jsonl" for name in ("blind", "key")]
    for path, data in zip(paths, (blind, keys), strict=True):
        immutable_rows(path, data)
    immutable(
        OUT / "diagnostic.json",
        {
            "training_ready": False,
            "sha256": {p.name: file_hash(p) for p in [report, *paths]},
            "count": len(keys),
        },
    )


if __name__ == "__main__":
    main()
