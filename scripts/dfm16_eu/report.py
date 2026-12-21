"""Reconcile sampled tokens across stages, source families and cap groups."""

import csv
from collections import Counter, defaultdict

from scripts.dfm16_story5.build import read, write

from .build import DEST
from .index import BASE, OUT, caps


def main():
    totals = Counter()
    report = []
    for e in range(3):
        groups = defaultdict(Counter)
        with (
            (DEST / f"epoch_{e}/inventory.csv").open() as f,
            (BASE / f"epoch_{e}/inventory.csv").open() as g,
        ):
            for row, parent, cap in zip(
                csv.DictReader(f), csv.DictReader(g), caps(e), strict=True
            ):
                assert (
                    row["response_source"]
                    == parent["response_source"]
                    == cap["response_source"]
                )
                if cap["group"] != "ultradata":
                    assert int(row["rows"]) == int(cap["posttrain"])
                x = Counter(
                    {
                        k: int(row[k])
                        for k in ("rows", "sampled_tokens", "response_tokens")
                    }
                )
                x["prompt_tokens"] = x["sampled_tokens"] - x["response_tokens"]
                x["removed_tokens"] = (
                    int(parent["sampled_tokens"]) - x["sampled_tokens"]
                )
                stage = row["stage"]
                origin = (
                    stage
                    if stage in ["dfm11", "dfm12", "dfm13", "dfm14"]
                    else "dfm15 and repairs"
                    if stage
                    in [
                        "native-repair",
                        "math-conditioning",
                        "math-conditioning-v1",
                        "dfm15-addition",
                    ]
                    else "dfm16"
                )
                for k, v in [
                    ("origin", origin),
                    ("stage", stage),
                    ("policy", cap["group"]),
                    ("source", row["response_source"].split("__")[0]),
                    ("total", "all"),
                ]:
                    groups[k, v].update(x)
        t = groups["total", "all"]
        review = read(DEST / f"epoch_{e}/review.json")
        assert (
            t["sampled_tokens"] == review["tokens"]
            and t["response_tokens"] == review["response_tokens"]
            and t["rows"] == review["rows"]
        )
        totals.update(t)
        for (k, v), x in groups.items():
            report.append(
                {
                    "epoch": e,
                    "breakdown": k,
                    "group": v,
                    **x,
                    "share_pct": round(
                        x["sampled_tokens"] * 100 / t["sampled_tokens"], 6
                    ),
                }
            )
    with (OUT / "sampled.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=report[0].keys())
        w.writeheader()
        w.writerows(report)
    write(
        OUT / "sampled.json",
        {
            "all_epochs": totals,
            "epochs": [r for r in report if r["breakdown"] != "source"],
        },
    )
    print(totals)
    for r in report:
        if (
            not r["epoch"]
            and r["breakdown"] in ("origin", "policy", "total")
            and r["rows"]
        ):
            print(r["group"], r["sampled_tokens"], r["response_tokens"], r["share_pct"])


if __name__ == "__main__":
    main()
