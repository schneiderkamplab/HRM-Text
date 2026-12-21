"""Descriptive DaLA edit strata. Preserve combining marks in every comparison."""

import unicodedata as ud
from collections import Counter, defaultdict

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import MODELS, OUT, votes


def kind(source, correction):
    if source == correction:
        return "copy"
    a, b = (ud.normalize("NFC", v) for v in (source, correction))
    if a == b:
        return "normalization"
    if a.lower() == b.lower():
        return "case"
    if "".join(a.split()) == "".join(b.split()):
        return "spacing"

    def bare(s):
        return "".join(c for c in s if ud.category(c)[0] not in "PZ")

    if bare(a) == bare(b):
        return "punctuation_or_spacing"
    if len(a) == len(b) and sum(x != y for x, y in zip(a, b, strict=True)) == 1:
        return "single_substitution"
    if a.split() != b.split() and Counter(a.split()) == Counter(b.split()):
        return "word_order"
    return "other"


def main():
    seen = set()
    for name, n in (("dala", 14600), ("rotated", 10907)):
        source = OUT / f"{name}.jsonl"
        data = list(rows(source))
        ids = {r["id"] for r in data}
        if len(data) != n or len(ids) != n or ids & seen:
            raise ValueError("coverage")
        seen.update(ids)
        for model in MODELS:
            journal = OUT / f"{name}-{model}.jsonl"
            if not journal.exists():
                continue
            decisions = votes(journal, model, ids)
            totals = defaultdict(Counter)
            groups = defaultdict(Counter)
            for r in data:
                edit = kind(r["source"], r["correction"])
                if (edit == "copy") != r["acceptable"] or (
                    name == "rotated" and r["acceptable"]
                ):
                    raise ValueError("label")
                vote = decisions[r["id"]]
                totals[edit][vote] += 1
                groups[f"{r.get('first_epoch', 0)}/{r['family']}/{edit}"][vote] += 1
            immutable(
                OUT / f"{name}-edits-{model}.json",
                {
                    "training_ready": False,
                    "totals": dict(totals),
                    "groups": dict(groups),
                    "source": file_hash(source),
                    "votes": file_hash(journal),
                },
            )
            print(name, model, dict(totals))


if __name__ == "__main__":
    main()
