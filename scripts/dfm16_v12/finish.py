"""Finalize the bounded assignment campaign without publishing sample data."""

import fcntl
import json
import tempfile
from collections import Counter
from pathlib import Path

from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12 import duplicates, resolve
from scripts.dfm16_v12.bind import Q, judge, rows, variants

OUTPUTS = (
    "resolved.jsonl",
    "resolved.json",
    "proposed-bindings.json",
    "staged.jsonl",
    "binding-duplicates.json",
    "binding-filter.jsonl",
    "binding-filter.json",
    "binding-candidates.jsonl",
)


def stage(root):
    selected = dict(read(root / "proposed-bindings.json"))
    denied = set()
    with (root / "staged.jsonl").open("x") as out:
        for record in rows(root / "bindings.jsonl"):
            key = record[4]
            if key not in selected:
                denied.add(judge.digest([record[8], record[9]]))
                continue
            perm, bound = next(variants(record[8]))
            if selected.pop(key) != [list(p) for p in perm] or bound != record[8]:
                raise ValueError("non-original assignment")
            print(json.dumps(record[:10]), file=out)
    if selected:
        raise ValueError("unstaged assignments")
    return denied


def filter_history(root, denied):
    report = read(root / "binding-duplicates.json")
    seen = {h for _, h in report["matches"]}
    counts = Counter()
    with (
        (root / "binding-filter.jsonl").open("x") as ledger,
        (root / "binding-candidates.jsonl").open("x") as out,
    ):
        for r in rows(root / "staged.jsonl"):
            key = duplicates.digest(r[6], r[7]).hex()
            if key in seen:
                status = "duplicate"
            elif any(
                judge.digest([r[8][: j + 1], r[9]]) in denied
                for j, m in enumerate(r[8])
                if m["role"] == "assistant"
            ):
                status = "history"
            else:
                status = "candidate"
                seen.add(key)
                print(json.dumps(r), file=out)
            counts[status] += 1
            print(json.dumps([r[4], status]), file=ledger)
    (root / "binding-filter.json").write_text(
        json.dumps({"counts": counts, "training_ready": False})
    )
    print(counts)


def main():
    with (
        (Q / "assignment-reviews.jsonl").open() as journal,
        tempfile.TemporaryDirectory(dir=Q) as tmp,
    ):
        fcntl.flock(journal, fcntl.LOCK_EX)
        root = Path(tmp)
        for name in ("assignment-reviews.jsonl", "bindings.jsonl", "bindings.json"):
            (root / name).symlink_to((Q / name).resolve())
        prior = resolve.Q, duplicates.Q
        try:
            resolve.Q = duplicates.Q = root
            resolve.resolve()
            denied = stage(root)
            duplicates.audit("staged.jsonl", "binding-duplicates.json")
            filter_history(root, denied)
        finally:
            resolve.Q, duplicates.Q = prior
        for name in OUTPUTS:
            if (Q / name).exists() and sha(root / name) != sha(Q / name):
                raise ValueError(f"frozen assignment drift {name}")
        for name in OUTPUTS:
            if not (Q / name).exists():
                (root / name).rename(Q / name)
        print("Verified", len(OUTPUTS), "assignment artifacts")


if __name__ == "__main__":
    main()
