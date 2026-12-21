"""Reconcile a reviewed shard against registered edits by parent, in either receipt order.

Run edition verify separately to authenticate the registry. This diagnostic
only reads ledger rows linked by numbered receipts and never admits data.
"""

import json
import sys
from collections import Counter
from pathlib import Path

BOOK = Path("data/dfm16/quality-revision/quota-01/verified")


def records(book, shard):
    for receipt in sorted(book.glob("[0-9]*.jsonl")):
        folder = json.loads(receipt.read_text())["folder"]
        if folder == shard or folder.startswith("patch"):
            with (book / folder / "ledger.jsonl").open() as stream:
                for line in stream:
                    yield folder, json.loads(line)


def report(book, lang, start):
    if start < 0 or start % 256 or lang not in ("da", "en"):
        raise ValueError("invalid shard")
    shard = f"{start:05}-{lang}"
    originals, edits = {}, {}
    for folder, row in records(book, shard):
        if folder == shard:
            if row["lang"] != lang or row["id"] in originals:
                raise ValueError("invalid original")
            originals[row["id"]] = row
        elif row.get("lang") == lang and start <= row["index"] < start + 256:
            if row["parent"] in edits:
                raise ValueError("duplicate repair")
            edits[row["parent"]] = row
    if not originals:
        raise ValueError("missing registered shard")
    requested = {k: v["index"] for k, v in originals.items() if v["manual"] == "edit"}
    if any(requested.get(k) != v["index"] for k, v in edits.items()):
        raise ValueError("repair does not match original")
    return {
        "originals": Counter(v["action"] for v in originals.values()),
        "repairs": Counter(v["action"] for v in edits.values()),
        "unregistered": sorted(requested[k] for k in requested.keys() - edits.keys()),
    }


if __name__ == "__main__":
    print(json.dumps(report(BOOK, sys.argv[1], int(sys.argv[2]))))
