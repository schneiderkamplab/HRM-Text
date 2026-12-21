"""Measure label skew from hypothetical pair filtering without changing any draws."""

from collections import Counter, defaultdict

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import MODELS, OUT, votes


def summarize(records):
    groups = defaultdict(Counter)
    occupied = [set() for _ in range(3)]
    for record in records:
        label = "copy" if record["acceptable"] else "edit"
        decisions = record["votes"]
        if len(decisions) != 2 or set(decisions) - {"accept", "reject", "unresolved"}:
            raise ValueError("invalid decisions")
        for e, pair in zip(range(3), record["positions"], strict=True):
            if not pair:
                continue
            if (
                len(pair) != 2
                or len(set(pair)) != 2
                or min(pair) < 0
                or occupied[e].intersection(pair)
            ):
                raise ValueError("pair collision")
            occupied[e].update(pair)
            c = groups[e, record["family"]]
            c[label] += 1
            if decisions == ["reject", "reject"]:
                c[label + "_rejected"] += 1
            if decisions == ["accept", "accept"]:
                c[label + "_accepted"] += 1
            if "unresolved" in decisions:
                c[label + "_unresolved"] += 1
    out = []
    for (epoch, family), c in sorted(groups.items()):
        if not c["copy"] or not c["edit"]:
            raise ValueError("missing class")
        out.append(
            {
                "epoch": epoch,
                "family": family,
                "counts": dict(c),
                "baseline_copy_surplus": c["copy"] - c["edit"],
                "copy_surplus_after_rejects": c["copy"]
                - c["edit"]
                + c["edit_rejected"]
                - c["copy_rejected"],
                "copy_surplus_accept_only": c["copy_accepted"] - c["edit_accepted"],
            }
        )
    return out


def main():
    proof = OUT / "dala-positions-01.json"
    pins = load(proof)["sha256"].copy()
    pins[proof.name] = file_hash(proof)
    records = {}
    for name in ("dala", "rotated"):
        diag = OUT / f"{name}-diagnostic.json"
        report = load(diag)
        pins[diag.name] = file_hash(diag)
        for f, h in report["sha256"].items():
            if pins.setdefault(f, h) != h:
                raise ValueError("inconsistent receipt")
        path = OUT / f"{name}.jsonl"
        pins.setdefault(path.name, file_hash(path))
        data = {r["id"]: r for r in rows(path)}
        checks = [votes(OUT / f"{name}-{m}.jsonl", m, data.keys()) for m in MODELS]
        counts = Counter()
        for k, r in data.items():
            if k in records or r["acceptable"] != (r["source"] == r["correction"]):
                raise ValueError("pair identity")
            decisions = [v[k] for v in checks]
            counts["/".join(decisions)] += 1
            records[k] = r | {"votes": decisions}
        if counts != report["unique"]:
            raise ValueError("vote totals")
    if any(file_hash(OUT / f) != h for f, h in pins.items()):
        raise ValueError("input drift")
    groups = summarize(
        records.pop(p["id"]) | p for p in rows(OUT / "dala-positions-01.jsonl")
    )
    if records or len(groups) != 3 * 73:
        raise ValueError("group coverage")
    epochs = []
    for e in range(3):
        part = [r for r in groups if r["epoch"] == e]
        counts = sum((Counter(r["counts"]) for r in part), Counter())
        if (
            len(part) != 73
            or counts["copy"] != 7300
            or counts["edit"] != (7300, 8292, 8523)[e]
        ):
            raise ValueError("epoch coverage")
        epochs.append(
            {
                "counts": counts,
                "changed_by_rejects": sum(
                    r["copy_surplus_after_rejects"] != r["baseline_copy_surplus"]
                    for r in part
                ),
                "changed_by_accept_only": sum(
                    r["copy_surplus_accept_only"] != r["baseline_copy_surplus"]
                    for r in part
                ),
            }
        )
    immutable(
        OUT / "dala-balance-01.json",
        {"training_ready": False, "sha256": pins, "groups": groups, "epochs": epochs},
    )
    print(epochs)


if __name__ == "__main__":
    main()
