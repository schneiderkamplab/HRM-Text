"""Resolve runner identity and record missing upstream revisions per benchmark."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from .manifest import PLAN, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    evidence = defaultdict(set)
    observed = defaultdict(set)
    with (args.audit / "items.jsonl").open() as stream:
        for record in map(json.loads, stream):
            key = record["suite"] + "/" + record["task"]
            evidence[key].update(record["jobs"])
            observed[key].add(
                (record.get("dataset"), record.get("revision"), record.get("split"))
            )
    pins = {}
    with (args.plan / "plan.snapshot.tsv").open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = row["family"] + "/" + row["name"]
            if row["job_id"] not in evidence.get(key, ()):
                continue
            directory = args.plan / "rows" / row["job_id"]
            paths = [
                *directory.glob("inspect/*.eval"),
                *directory.glob("generations/*/*.jsonl"),
                *directory.glob("proxy_payloads.jsonl"),
                *directory.glob("euroeval_benchmark_results.jsonl"),
                *directory.glob("scored_predictions.jsonl"),
            ]
            if row["family"] == "euroeval":
                splits = {
                    split for _, _, split in observed[key] if split in ("val", "test")
                }
                for split in splits:
                    paths.extend(directory.glob(f"cache/*/*/*/*/*-{split}.arrow"))
            pins[row["job_id"]] = {str(f): digest(f) for f in paths}
    output = {
        "receipts": pins,
        "tasks": {
            k: {
                "jobs": sorted(evidence[k]),
                "editions": [
                    {
                        "dataset": d,
                        "revision": r,
                        "split": s,
                        "upstream_revision_recorded": bool(r),
                    }
                    for d, r, s in sorted(values, key=str)
                ],
            }
            for k, values in observed.items()
        },
    }
    dest = args.audit / "editions.json"
    dest.with_suffix(".tmp").write_text(json.dumps(output, indent=2))
    dest.with_suffix(".tmp").replace(dest)


if __name__ == "__main__":
    main()
