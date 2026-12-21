"""Reconcile reserve survivor coverage against verified votes and receipt ledgers."""

import sys
from collections import Counter

from scripts.dfm16_quota import reserve_edit as r

s = r.s


def reconcile(expected, ledger):
    actual = [(row["index"], row["original"]) for row in ledger]
    if actual != expected:
        raise ValueError("missing, reordered, duplicate or unexpected reserve decision")
    return Counter((row["first_read"], row["action"]) for row in ledger)


def report(lang):
    if lang not in ("da", "en"):
        raise ValueError(lang)
    deck = s.read(r.ROOT / f"{lang}.jsonl")
    if not deck or deck != s.ordered(s.read(s.ROOT / "reserve.jsonl"), lang):
        raise ValueError("reserve drift")
    book = r.supplement.BOOK
    recorded = [s.read(path)[0]["folder"] for path in sorted(book.glob("[0-9]*.jsonl"))]
    counts = Counter()
    for start in range(0, len(deck), 256):
        batch = deck[start : start + 256]
        votes = r.checks(r.ROOT / f"{start:05}-{lang}", batch, lang)
        for offset in range(0, len(batch), 32):
            tag = f"reserve_{lang}_{start + offset:05}"
            expected = [
                (i, p["id"])
                for i, p in enumerate(batch[offset : offset + 32], start + offset)
                if s.old.build.eligible(p, votes[p["id"]]) == "intact"
            ]
            if recorded.count(tag) != 1:
                raise ValueError(f"expected exactly one receipt for {tag}")
            counts.update(reconcile(expected, s.read(book / tag / "ledger.jsonl")))
    return len(deck), counts


if __name__ == "__main__":
    print(report(sys.argv[1]))
