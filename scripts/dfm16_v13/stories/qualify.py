"""Offline replay of journals and editorial selection. No training release."""

from collections import Counter, defaultdict

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import grams
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.stories import campaign, edition, review
from scripts.dfm16_v13.stories.campaign import BRIEFS, MODELS, ROOT, exp


def screen(data, briefs, refs):
    owners = defaultdict(set)
    flags = defaultdict(set)
    known = set().union(*(grams(p["messages"][1]["content"], 5) for p in refs))
    for p in data:
        k = p["id"]
        q, a = (m["content"] for m in p["messages"])
        b = briefs[p["family"]]
        if q != b["request"] or p["language"] != b["language"]:
            raise ValueError("wrong brief")
        owners["request", tuple(words(q)[:2])].add(k)
        owners["answer", tuple(words(a)[:3])].add(k)
        for g in grams(a, 5) - grams(q, 5):
            owners["phrase", g].add(k)
            if g in known or g in grams(b["seed"], 5):
                flags[k].add("overlap")
    for (kind, _), ids in owners.items():
        if len(ids) > 1:
            for k in ids:
                flags[k].add(kind)
    return flags


def qualify():
    pins = {}

    def exact(name, data):
        path = ROOT / f"{name}.jsonl"
        if list(rows(path)) != data:
            raise ValueError(name)
        pins[path.name] = file_hash(path)

    previous = review.PREVIOUS
    for name in ("blind.jsonl", "seeds.jsonl", "key.jsonl"):
        if file_hash(previous / name) != load(previous / "verified.json")["pins"][name]:
            raise ValueError(name)
    data = campaign.build()
    exact("briefs", data)
    for lang, prompt in campaign.STYLE.items():
        for m in MODELS:
            items = [
                (p["id"], None, p["request"]) for p in data if p["language"] == lang
            ]
            verify.verify_batch("write-" + lang, m, prompt, items, pins, True)
    drafts = review.drafts()
    exact("blind", [review.visible(p) for p in drafts])
    edited = edition.build()
    exact("edited", edited)
    votes = defaultdict(list)
    failed = Counter()
    for m in MODELS:
        for tag, prompt in review.PROMPTS.items():
            decisions = verify.verify_batch(
                tag, m, prompt, review.batch(drafts, m, tag), pins
            )
            if tag not in edition.CHECKS:
                failed[tag] += sum(v is None for v in decisions.values())
                continue
            decisions.update(
                verify.verify_batch(
                    "edited-" + tag, m, prompt, edition.batch(edited), pins
                )
            )
            for (k, _), v in decisions.items():
                votes[k].append(v)

    def passes(k, n=4):
        if len(votes[k]) != n:
            raise ValueError("coverage")
        return all(v == "accept" for v in votes[k])

    calibration = Counter(
        (label + "_" + ("pass" if passes(k) else "held"))
        for k, _, label in review.controls()
    )
    briefs = {p["family"]: p for p in data}
    flags = screen(edited, briefs, exp.reference())
    candidates = []
    holds = {}
    for p in edited:
        k = p["id"]
        if not passes(k):
            flags[k].add("review")
        if flags[k]:
            holds[briefs[p["family"]]["id"]] = sorted(flags[k])
        else:
            candidates.append(
                {
                    **p,
                    "form": briefs[p["family"]]["form"],
                    "source": briefs[p["family"]]["source"],
                }
            )
    immutable_rows(ROOT / "candidates.jsonl", candidates)
    pins["candidates.jsonl"] = file_hash(ROOT / "candidates.jsonl")
    report = {
        "training_ready": False,
        "pins": pins,
        "files": {
            f.name: file_hash(f)
            for f in BRIEFS.parent.iterdir()
            if f.suffix in (".tsv", ".py", ".jsonl")
        },
        "held": holds,
        "calibration": calibration,
        "invalid": failed,
        "draft_pass": sum(passes(p["id"], 2) for p in drafts),
        "edited": sum(p["edited"] for p in edited),
        "candidates": Counter(p["language"] for p in candidates),
    }
    print({k: v for k, v in report.items() if k not in ("pins", "files")})
    immutable(ROOT / "receipt.json", report)


def main():
    old = verify.ROOT
    try:
        verify.ROOT = ROOT
        qualify()
    finally:
        verify.ROOT = old


if __name__ == "__main__":
    main()
