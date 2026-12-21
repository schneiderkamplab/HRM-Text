"""Measure request duplication, edit count errors and false acceptance of blinded drafts."""

from collections import Counter, defaultdict
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_gate import grams
from scripts.dfm16_v12.story_workbench import MODELS, NAME, ROOT, decode


def main():
    report = ROOT / f"{NAME}-replay.json"
    pins = load(report)["pins"]
    if any(file_hash(ROOT / f) != h for f, h in pins.items()):
        raise ValueError("pin mismatch")

    def read(label):
        return list(rows(ROOT / f"{NAME}-{label}.jsonl"))

    notes = Path(__file__).with_name("workbench.tsv")
    votes = {r["hash"]: r for r in read("decisions")}
    counts = Counter()
    audit = []
    for i, (line, p) in enumerate(
        zip(notes.read_text().splitlines(), read("blind"), strict=True)
    ):
        idx, d, reason = line.split("\t")
        k = p.pop("hash")
        if (
            int(idx) != i
            or d not in ("clear", "inspect", "hold")
            or not reason
            or k != digest(p)
        ):
            raise ValueError("inspection")
        v = votes[k]
        outcome = (
            "reject"
            if any(r != "accept" for r in v["votes"].values())
            else "collision"
            if v["flags"]
            else "pass"
        )
        counts[d + "/" + outcome] += 1
        audit.append([k, d, reason, outcome])
    briefs = {r["id"]: r for r in read("briefs")}
    edits = Counter()
    for r in read("edits-" + MODELS[1]):
        wanted = briefs[r["id"]]["changes"]
        try:
            actual = len(decode(r["decision"])["edits"])
        except (ValueError, TypeError, KeyError):
            actual = "invalid"
        edits[f"{wanted}/{actual}"] += 1
    phrases = defaultdict(Counter)
    for r in read("request-" + MODELS[1]):
        lang = briefs[r["id"]]["language"]
        phrases[lang].update(" ".join(g) for g in sorted(grams(r["decision"], 6)))
    repeated = {
        lang: {g: n for g, n in c.most_common() if n > 1} for lang, c in phrases.items()
    }
    immutable(
        ROOT / f"{NAME}-inspection.json",
        {
            "training_ready": False,
            "replay": file_hash(report),
            "notes": file_hash(notes),
            "inspection": audit,
            "counts": counts,
            "edit_counts": edits,
            "repeated": repeated,
        },
    )
    print(counts, edits)


if __name__ == "__main__":
    main()
