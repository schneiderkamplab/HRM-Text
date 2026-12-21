"""Measure unchanged yield without promoting the experiment."""

from collections import Counter

from scripts.dfm16_quota import admit
from scripts.dfm16_quota import anchored as a
from scripts.dfm16_quota import screen as s


def replay():
    seeds = a.seeds()
    if seeds != s.read(a.OUT / "seeds.jsonl"):
        raise ValueError("source drift")
    labels = admit.notes(admit.HERE / "anchored.txt")
    for lang in a.BASE:
        folder = a.OUT / lang
        batch = [p for p in seeds if p["language"] == lang]
        for name in ("drafts.jsonl", "pins.jsonl"):
            if not (folder / "write" / name).is_file():
                raise ValueError("incomplete")
        data = a.parse(lang, batch)
        checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
        if len(checks) != 2:
            raise ValueError("axes")
        stats = Counter()
        for p in data:
            verdict, _ = labels.pop((lang, int(p["seed_id"][3:])))
            ok = s.old.build.eligible(p, [c[p["id"]] for c in checks]) == "intact"
            stats[verdict, ok] += 1
        print(lang, len(batch) - len(data), "missing", stats, flush=True)
    if labels:
        raise ValueError("unmatched labels")


if __name__ == "__main__":
    replay()
