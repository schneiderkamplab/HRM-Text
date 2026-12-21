"""Flag source line replies for editorial review without changing audit votes."""

import re
import sys
from collections import Counter
from pathlib import Path

from scripts.dfm16_quota.source_coverage import ROOT, rows

CLOSING = re.compile(r'(?<=\S)[«”"]\s+[^"»“\s]')


def findings(story, answer):
    if re.search(r'([»«“”"])\1', answer):
        yield "doubled quote"
    if CLOSING.search(answer):
        yield "text after quote"
    if answer.strip('»«“”"') not in story:
        yield "nonliteral"


def scan(files):
    counts = Counter()
    for path in files:
        for record in rows(path):
            if record["task"] != "line" or not record.get("seed_id"):
                continue
            counts[record["language"]] += 1
            _, story, question, answer = (m["content"] for m in record["messages"])
            flags = list(findings(story, answer))
            if flags:
                print(record["seed_id"], flags, question, answer)
    return counts


if __name__ == "__main__":
    files = (
        map(Path, sys.argv[1:])
        if sys.argv[1:]
        else sorted((ROOT / "verified").glob("*/selected/edition-packets.jsonl"))
    )
    print(scan(files))
