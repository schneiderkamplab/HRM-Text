"""Measure title-only repairs separately from edits to dialogue content."""

import json
import re
import sys
from collections import Counter

from scripts.dfm16_quota.coverage_report import BOOK, records, report


def scope(before, after):
    title = re.search("“([^”]+)”", before[0]["content"])
    if title and before[:1] == after[:1] and before[2:] == after[2:]:
        for separator in (" — ", ". ", "\n\n", "\n"):
            if after[1]["content"] == title[1] + separator + before[1]["content"]:
                return "title_only"
    return "other"


def counts(book, start):
    if report(book, "en", start)["unregistered"]:
        raise ValueError("incomplete repairs")
    originals = [
        json.loads(line) for line in (book.parent / "en.jsonl").read_text().splitlines()
    ]
    result = Counter()
    for folder, row in records(book, f"{start:05}-en"):
        if (
            not folder.startswith("patch")
            or row.get("lang") != "en"
            or not start <= row["index"] < start + 256
        ):
            continue
        source = originals[row["index"]]
        if source["id"] != row["parent"]:
            raise ValueError("wrong parent")
        drafts = (book.parent / folder / "drafts.jsonl").read_text().splitlines()
        (draft,) = [d for d in map(json.loads, drafts) if d["id"] == row["id"]]
        result[scope(source["messages"], draft["messages"]), row["action"]] += 1
    return result


if __name__ == "__main__":
    print(counts(BOOK, int(sys.argv[1])))
