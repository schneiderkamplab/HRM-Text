"""Reconcile blind editorial notes and verified audits per source and prompt arm."""

import sys
from collections import Counter

from scripts.dfm16_quota import admit
from scripts.dfm16_quota import paired as test
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE


def evaluate(lang):
    data = test.seeds()
    if data != s.read(test.OUT / "seeds.jsonl"):
        raise ValueError("seed drift")
    batch = [q for q in data if q["language"] == lang]
    folder = test.OUT / lang
    arms = {}
    unique = {}
    for arm, examples in [("plain", ""), ("examples", test.EXAMPLES[lang])]:
        path = folder / arm
        if not (path / "drafts.jsonl").is_file() or not (path / "pins.jsonl").is_file():
            raise ValueError("writer incomplete")
        drafts = test.parse(path, lang, batch, test.PROMPTS[lang] + examples)
        arms[arm] = drafts
        unique.update({q["id"]: q for q in drafts})
    blind = [unique[k] for k in sorted(unique)]
    if blind != s.read(folder / "blind.jsonl"):
        raise ValueError("blind order drift")
    labels = admit.notes(HERE / f"paired-{lang}.txt")
    if set(labels) != {(lang, i) for i in range(len(blind))}:
        raise ValueError("label coverage")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, blind, lang)]
    if len(checks) != 2:
        raise ValueError("axes")
    manual = {p["id"]: labels[lang, i][0] == "pass" for i, p in enumerate(blind)}
    accepted = {
        p["id"]: s.old.build.eligible(p, [c[p["id"]] for c in checks]) == "intact"
        for p in blind
    }
    results = {}
    for arm, drafts in arms.items():
        stats = Counter((manual[p["id"]], accepted[p["id"]]) for p in drafts)
        starts = Counter(
            " ".join(p["messages"][0]["content"].lower().split()[:3]) for p in drafts
        )
        print(
            lang, arm, len(batch) - len(drafts), "missing", stats, starts.most_common(3)
        )
        results[arm] = {
            p["seed_id"] for p in drafts if manual[p["id"]] and accepted[p["id"]]
        }
    print(
        "both gates by source, plain vs examples",
        Counter(
            (p["id"] in results["plain"], p["id"] in results["examples"]) for p in batch
        ),
    )


if __name__ == "__main__":
    for lang in sys.argv[1:] or ["da", "en"]:
        evaluate(lang)
