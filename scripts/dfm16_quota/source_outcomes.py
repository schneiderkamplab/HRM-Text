"""Measure registered first-revision yield by the reason for editing a source."""

from collections import Counter

from scripts.dfm16_quota.source_coverage import ROOT, rows


def reason(row):
    editorial = row["manual"] != "pass"
    votes = [vote for pair in row["votes"] for vote in pair]
    if "reject" in votes:
        machine = "reject"
    elif None in votes:
        machine = "missing"
    elif votes == ["accept"] * 4:
        machine = "accept"
    else:
        raise ValueError(row["votes"])
    return ("edit" if editorial else "pass", machine)


def report(book):
    results = {}
    for pattern in ("revised_*", "english_revision_*", "missed_en_*"):
        for path in book.glob(f"{pattern}/ledger.jsonl"):
            for row in rows(path):
                key = row["lang"], row["index"], row["parent"]
                if key in results:
                    raise ValueError(("duplicate revision", key))
                results[key] = row["action"]
    counts = Counter()
    for path in book.glob("source_*/ledger.jsonl"):
        for row in rows(path):
            if row["action"] not in ("edit", "review-disagreement"):
                continue
            key = row["lang"], row["index"], row["id"]
            counts[key[0], reason(row), results.pop(key, "unregistered")] += 1
    if results:
        raise ValueError(("unmatched revisions", sorted(results)))
    return counts


if __name__ == "__main__":
    counts = report(ROOT / "verified")
    for lang, group in sorted({(lang, group) for lang, group, _ in counts}):
        outcomes = {
            action: n
            for (language, reason_group, action), n in counts.items()
            if (language, reason_group) == (lang, group)
        }
        print(lang, *group, sum(outcomes.values()), outcomes)
