"""Publish stratified evidence and an explicit queue for uncertified model-only decisions."""

import csv
import json
from collections import Counter

from scripts.dfm16_v5.policy import RULES, D, leak, load, read


def main():
    summary = json.loads((D / "summary.json").read_text())
    ledger = {r["id"]: r for r in load("ledger")}
    seen = {r["id"] for r in read("synthetic-screen")}
    coverage = Counter()
    unresolved = []
    for r in load("sample"):
        k = r["id"]
        a = ledger[k]
        if r["group"] == "fresh":
            if k in seen:
                raise ValueError(k)
            coverage[r["language"], r["task"]] += 1
        if not a["after"] and not a["repaired"] and a["primary"] == "reject":
            unresolved.append(a)
    if len(coverage) != 114 or set(coverage.values()) != {100}:
        raise ValueError(coverage)
    if len(unresolved) != summary["totals"]["unresolved"]:
        raise ValueError("unresolved")
    with (D / "unresolved.jsonl").open("w") as f:
        for a in unresolved:
            print(json.dumps(a), file=f)
    results = []
    for lang in RULES:
        s = summary["by_language"][lang]
        r = dict(
            language=lang,
            **summary["calibration"][lang],
            primary_hold=lang in summary["eligible_for_primary_hold"],
        )
        for key in [
            "before",
            "after",
            "fresh_accept",
            "fresh_reject",
            "fresh_None",
            "held",
            "targets_held",
            "repaired",
            "formatted",
            "unresolved",
        ]:
            r[key] = s.get(key, 0)
        if r["before"] - r["after"] != r["held"]:
            raise ValueError(lang)
        results.append(r)
    with (D / "languages.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
    tags = {}
    for r in load("leaks"):
        tag = leak(r)
        if tag:
            a = ledger[r["id"]]
            if not a["after"] or tag not in a["reasons"]:
                raise ValueError(r["id"])
            tags.setdefault(tag, set()).add(r["id"])
    print("rules", {k: len(v) for k, v in tags.items()})
    print("unique rules", len(set.union(*tags.values())))
    print("independent holdout", sum(1 for _ in load("natural")))
    print(summary["totals"])


if __name__ == "__main__":
    main()
