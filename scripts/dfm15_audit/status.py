"""Summarize committed backing-token coverage for an active audit."""

import argparse
import json
import time
from pathlib import Path


def summarize(audit):
    run = json.loads((audit / "run.json").read_text())
    total = json.loads((audit / "corpus.json").read_text())["shape"][0]
    directory = audit / "partitions" / run["identity"]
    receipts = []
    for path in directory.glob("*.json"):
        row = json.loads(path.read_text())
        if row["identity"] != run["identity"]:
            raise ValueError(f"foreign receipt in {directory}")
        receipts.append((row["start"], row["end"], path.stat().st_mtime, row["hits"]))
    cursor = 0
    gaps = []
    for start, stop, _, _ in sorted(receipts):
        if not cursor <= start < stop <= total:
            raise ValueError(f"overlapping or invalid interval {start}:{stop}")
        if cursor < start:
            gaps.append((cursor, start))
        cursor = stop
    if cursor < total:
        gaps.append((cursor, total))
    scanned = sum(b - a for a, b, _, _ in receipts)
    now = time.time()
    recent = [(a, b, t) for a, b, t, _ in receipts if t >= now - 600]
    seconds = min(600, now - run["updated"])
    rate = (
        sum(b - a for a, b, _ in recent) / seconds
        if seconds > 0 and recent and run["phase"] == "scan"
        else None
    )
    return {
        "phase": run["phase"],
        "workers": run.get("workers"),
        "identity": run["identity"],
        "partitions": len(receipts),
        "scanned_tokens": scanned,
        "stored_tokens": total,
        "percent": 100 * scanned / total,
        "field_occurrences": sum(n for *_, n in receipts),
        "missing_intervals": len(gaps),
        "seconds_since_last_receipt": (
            now - max(t for _, _, t, _ in receipts) if receipts else None
        ),
        "recent_tokens_per_second": rate,
        "remaining_scan_hours": (total - scanned) / rate / 3600 if rate else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.audit), indent=2))


if __name__ == "__main__":
    main()
