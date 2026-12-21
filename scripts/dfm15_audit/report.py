"""Merge checksummed partitions and intersect physical hits with scheduled rows."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .manifest import CORPUS, digest


def epoch_join(hits, output):
    intervals = sorted({(r["token_start"], r["token_end"]) for r in hits})
    starts = np.array([a for a, _ in intervals], dtype=np.int64)
    max_length = max((b - a for a, b in intervals), default=0)
    counts = defaultdict(Counter)
    with output.open("w") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["token_start", "token_end", "epoch", "row", "segment", "overlap"]
        )
        if not intervals:
            return counts
        for directory in sorted(CORPUS.glob("epoch_*")):
            for segment in ["inst", "resp"]:
                pos, length = [
                    np.load(directory / f"{segment}_{suffix}.npy", mmap_mode="r")
                    for suffix in ("start", "len")
                ]
                if len(pos) != len(length):
                    raise ValueError(f"unpaired arrays in {directory}")
                for a in range(0, len(pos), 2**20):
                    left = pos[a : a + 2**20]
                    right = left + length[a : a + 2**20]
                    lo = starts.searchsorted(left - max_length, side="right")
                    hi = starts.searchsorted(right)
                    for i in np.flatnonzero((lo < hi) & (right > left)):
                        for index in range(lo[i], hi[i]):
                            x, y = intervals[index]
                            if y <= left[i]:
                                continue
                            mode = (
                                "full" if left[i] <= x and y <= right[i] else "partial"
                            )
                            counts[(x, y)][f"{directory.name}/{segment}/{mode}"] += 1
                            writer.writerow(
                                [x, y, directory.name, int(a + i), segment, mode]
                            )
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("identity")
    parser.add_argument(
        "--starts-file",
        type=Path,
        help="restrict report to this JSON array of partition starts",
    )
    args = parser.parse_args()
    root = args.audit / "partitions" / args.identity
    receipts = sorted(
        (json.loads(p.read_text()) for p in root.glob("*.json")),
        key=lambda r: r["start"],
    )
    if args.starts_file:
        starts = set(json.loads(args.starts_file.read_text()))
        receipts = [r for r in receipts if r["start"] in starts]
        if {r["start"] for r in receipts} != starts:
            raise ValueError("requested partitions are unfinished")
    total = len(np.load(CORPUS / "tokens.npy", mmap_mode="r"))
    hits, gaps = [], []
    cursor = 0
    if not receipts:
        parser.error("no completed partitions")
    for r in receipts:
        start, end = r["start"], r["end"]
        path = root / f"{start}-{end}.jsonl"
        if (
            r["identity"] != args.identity
            or not cursor <= start < end <= total
            or digest(path) != r["sha256"]
        ):
            raise ValueError(f"invalid or overlapping partition {path}")
        with path.open() as stream:
            part = [json.loads(line) for line in stream]
        if len(part) != r["hits"]:
            raise ValueError(f"row count mismatch in {path}")
        if start > cursor:
            gaps.append([cursor, start])
        cursor = end
        hits.extend(part)
    if cursor < total:
        gaps.append([cursor, total])
    counts = epoch_join(hits, args.audit / "epoch-occurrences.csv")
    with (args.audit / "matches.jsonl").open("w") as stream:
        for hit in hits:
            hit["epoch_selections"] = counts[(hit["token_start"], hit["token_end"])]
            print(json.dumps(hit), file=stream)
    report = json.loads((args.audit / "coverage.json").read_text())
    for name, row in report.items():
        subset = [h for h in hits if f"{h['suite']}/{h['task']}" == name]
        row.update(
            candidate_items=len({(h["item"], h["use"]) for h in subset}),
            physical_spans=len({(h["token_start"], h["token_end"]) for h in subset}),
        )
    summary = {
        "identity": args.identity,
        "stored_tokens": total,
        "scanned_tokens": sum(r["end"] - r["start"] for r in receipts),
        "missing_token_ranges": gaps,
        "tasks": report,
    }
    (args.audit / "report.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True)
    )


if __name__ == "__main__":
    main()
