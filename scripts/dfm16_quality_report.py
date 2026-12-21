"""Reconcile DFM15, the additions, and the draft without counting review flags as defects."""

import csv
import json
from collections import Counter

from scripts.dfm16_quality_build import DEST
from scripts.dfm16_quality_candidate import PREFIX
from scripts.dfm16_quality_exposure import OUT


def totals(rows):
    return [
        sum(int(r[field]) for r in rows)
        for field in ("rows", "sampled_tokens", "response_tokens")
    ]


def report():
    coverage = json.loads((OUT / "coverage.json").read_text())
    with (OUT / "prefix-targets.jsonl").open() as f:
        prefix = Counter(row["source"] for row in map(json.loads, f))
    for epoch in range(3):
        folder = DEST / f"epoch_{epoch}"
        with (OUT / f"dfm16-{epoch}.csv").open() as f:
            inventory = list(csv.DictReader(f))
        parent = [r for r in inventory if not r["stage"].startswith("sampled_dfm16")]
        additions = [r for r in inventory if r["stage"].startswith("sampled_dfm16")]
        additions.sort(key=lambda r: -int(r["response_tokens"]))
        extra = totals(additions)
        changes = json.loads((folder / "decisions.json").read_text())
        if epoch == 0:
            with (OUT / "additions-ranked.csv").open("w") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        *additions[0],
                        "addition_response_share",
                        "package_samples",
                        "sampled_targets",
                    ]
                )
                for r in additions:
                    name = r["response_source"]
                    packages = coverage[name]
                    if packages and sum(p["available"] for p in packages) != int(
                        r["eligible_rows"]
                    ):
                        raise ValueError(name)
                    if not packages and not prefix[name]:
                        raise ValueError(name)
                    writer.writerow(
                        [
                            *r.values(),
                            int(r["response_tokens"]) / extra[2],
                            sum(p["drawn"] for p in packages),
                            prefix[name],
                        ]
                    )
        with (OUT / f"comparison-{epoch}.csv").open("w") as f:
            writer = csv.writer(f)
            writer.writerow(["mixture", "rows", "sampled_tokens", "response_tokens"])
            writer.writerow(["dfm15_parent", *totals(parent)])
            writer.writerow(["dfm16_additions", *extra])
            writer.writerow(["dfm16_original", *totals(inventory)])
            writer.writerow(
                [
                    "quarantine_inherited",
                    *totals(
                        [r for r in parent if r["response_source"].startswith(PREFIX)]
                    ),
                ]
            )
            writer.writerow(
                [
                    "quarantine_additions",
                    len(changes),
                    sum(r["tokens"] for r in changes),
                    sum(r["response_tokens"] for r in changes),
                ]
            )
            for r in inventory:
                if r["response_source"].startswith(PREFIX):
                    r.update(rows=0, sampled_tokens=0, response_tokens=0)
                elif matched := [
                    c for c in changes if c["source"] == r["response_source"]
                ]:
                    r.update(
                        rows=int(r["rows"]) - len(matched),
                        sampled_tokens=int(r["sampled_tokens"])
                        - sum(c["tokens"] for c in matched),
                        response_tokens=int(r["response_tokens"])
                        - sum(c["response_tokens"] for c in matched),
                    )
            review = json.loads((folder / "review.json").read_text())
            if totals(inventory) != [
                review[k] for k in ("rows", "tokens", "response_tokens")
            ]:
                raise ValueError("Unexplained exposure change")
            writer.writerow(["dfm16_review", *totals(inventory)])
        with (OUT / f"review-inventory-{epoch}.csv").open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(inventory[0]))
            writer.writeheader()
            writer.writerows(inventory)


def bundle():
    """Package verified summaries without bundling the backing or conversations."""
    from hashlib import sha256
    from zipfile import ZIP_DEFLATED, ZipFile

    paths = [
        OUT / name
        for name in (
            "additions-ranked.csv",
            "dala-labels.csv",
            "structure.json",
            "screen-counts.json",
            "icelandic-connectives.json",
            "fo-counts.json",
            "balance.json",
            "cursors.json",
            "manual.jsonl",
        )
    ]
    identities = None
    for epoch in range(3):
        folder = DEST / f"epoch_{epoch}"
        receipt = OUT / f"readback-{epoch}.json"
        readback = json.loads(receipt.read_text())
        stats = json.loads((folder / "review.json").read_text())
        if (
            readback["rows"] != stats["rows"]
            or readback["excluded"]
            != stats["added_quarantine"] + stats["inherited_quarantine"]
        ):
            raise ValueError(receipt)
        ids = {r["id"] for r in json.loads((folder / "decisions.json").read_text())}
        if len(ids) != stats["added_quarantine"] or (
            identities is not None and identities != ids
        ):
            raise ValueError(folder)
        identities = ids
        paths.extend(
            [
                receipt,
                folder / "review.json",
                folder / "decisions.json",
                OUT / f"comparison-{epoch}.csv",
                OUT / f"review-inventory-{epoch}.csv",
                OUT / f"dfm16-{epoch}.csv",
            ]
        )
    if json.loads((OUT / "balance.json").read_text())["base"] != str(DEST):
        raise ValueError("Stale experiment")
    with ZipFile(OUT / "review-evidence.zip", "w", ZIP_DEFLATED) as z:
        for path in paths:
            z.write(path, path.relative_to(OUT))
        z.write("wiki/pages/dfm16-quality-revision.md", "report.md")
        z.writestr(
            "SHA256SUMS",
            "".join(
                f"{sha256(z.read(name)).hexdigest()}  {name}\n" for name in z.namelist()
            ),
        )


if __name__ == "__main__":
    import sys

    report()
    if "--bundle" in sys.argv:
        bundle()
