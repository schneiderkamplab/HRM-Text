"""Apply editorial choices to the exact bilingual development edition."""

from collections import defaultdict

from dfm12.io import file_hash, rows
from scripts.dfm16_v12.story_bilingual import (
    EDITION,
    ROOT,
    baseline,
    english,
    native,
    package,
)
from scripts.dfm16_v12.story_gate import TOKEN

PARENT_HASH = "0dbc313ef82a9aae55c3c27aa2df9df59844b882b0fb2638d3a331336f208e2d"
# Repeated personal names identified by inspecting this edition's capitalized tokens.
NAMES = set("Anne Emmanuel Kim Leo Lily Maria Mia Peter Samuel".casefold().split())
HOLDS = {
    "fresh-03-009": "Anne and Kim",
    "fresh-03-017": "old map leads to magical place and lesson, prefer Rita's orchard",
    "fresh-03-029": "Mia",
    "fresh-03-034": "Anne and Samuel",
    "fresh-03-037": "Maria and Samuel",
    "fresh-03-038": "Leo and Samuel",
    "fresh-03-044": "Samuel",
    "fresh-03-058": "Peter",
    "fresh-03-062": "Samuel and duplicate school worries relieved through letters",
    "fresh-03-078": "Emmanuel and Lily",
    "fresh-03-079": "Anne",
    "fresh-03-082": "Samuel",
}


def cast(data):
    found = defaultdict(set)
    for p in data:
        for m in p["messages"]:
            for word in NAMES.intersection(TOKEN.findall(m["content"].casefold())):
                found[word].add(p["id"])
    return {k: sorted(v) for k, v in found.items() if len(v) > 1}


def select(data, holds):
    if not holds.keys() <= {p["id"] for p in data}:
        raise ValueError("unknown hold")
    kept = [p for p in data if p["id"] not in holds]
    if cast(kept):
        raise ValueError("recurring names")
    return kept


if __name__ == "__main__":
    path = ROOT / (EDITION + "-packets.jsonl")
    data = list(rows(path))
    if (
        file_hash(path) != PARENT_HASH
        or data != baseline() + english()[0] + native()[0]
    ):
        raise ValueError("reviewed edition changed")
    package(
        "bilingual-screen-02",
        select(data, HOLDS),
        {
            "parent_packets_sha256": PARENT_HASH,
            "recurring_names": cast(data),
            "held": HOLDS,
        },
    )
