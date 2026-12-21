"""Reconcile review evidence and export an isolated local story supplement."""

import re
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load
from scripts.dfm16_jury.report import MODELS, check_manifest
from scripts.dfm16_jury.rules import flags
from scripts.dfm16_rescue import audit, quality, recheck
from scripts.dfm16_rescue.audit import OUT, ROOT, read, write
from scripts.dfm16_ten.edition import export, normalized
from scripts.dfm16_v12.story_gate import grams
from scripts.dfm16_v13 import verify

HERE = Path("scripts/dfm16_rescue")


def verify_votes(folder, batch, prompt):
    verify.ROOT = folder
    pins = {}
    result = {k: [] for k, _, _ in batch}
    for model in MODELS:
        last = verify.verify_batch("vote", model, prompt, batch, pins)
        for k, history in result.items():
            history.append(last[k, model])
    saved = read(folder / "votes.jsonl")
    if (
        pins != load(folder / "pins.json")
        or len(saved) != len(result)
        or {r["id"]: r["votes"] for r in saved} != result
    ):
        raise ValueError(folder)
    return result


def fresh(votes):
    labels = []
    for line in (HERE / "fresh.txt").read_text().splitlines():
        start, *codes = line.split()
        if int(start) != len(labels) + 1 or len(codes) != 20:
            raise ValueError(start)
        labels.extend(codes)
    keys = read(OUT / "next-key.jsonl")[:200]
    if len(labels) != 200:
        raise ValueError("fresh")
    source = read(audit.D / "selection.jsonl")
    data = []
    for p, code in zip(keys, labels, strict=True):
        row = source[p["line"] - 1]
        if row["id"] != p["id"] or not re.fullmatch(
            "A|(?:[lpmcetsu]+|[LPMCETSU]+):.+", code
        ):
            raise ValueError(p)
        label = "clean" if code == "A" else "hold" if code[0].isupper() else "edit"
        data.append(
            {
                **p,
                "language": row["language"],
                "label": label,
                "code": code,
                "votes": votes[p["id"]],
            }
        )
    write(ROOT / "fresh.jsonl", data)
    for lang in ("da", "en"):
        sub = [r for r in data if r["language"] == lang]
        print(
            lang,
            Counter(r["label"] for r in sub),
            Counter(r["label"] for r in sub if r["votes"] == ["accept"] * 2),
        )
    return {r["id"] for r in data}


def eligible(p, checks):
    if not checks or any(v != ["accept", "accept"] for v in checks):
        return "review-disagreement"
    if set(flags(p)) & {
        "hint",
        "follow",
        "double-request",
        "comma",
        "morphology",
        "diction",
    }:
        return "structural"
    return "edited" if "parent" in p else "intact"


def main():
    if (
        file_hash(OUT / "manifest.jsonl")
        != "c354ba1b7c2785fd7b6e65f1751f48fd02dc2c31602b7d199458c173cc770a3c"
    ):
        raise ValueError("jury")
    check_manifest()
    test = fresh(verify_votes(ROOT, audit.batch(), audit.PROMPT))
    repairs = verify_votes(ROOT / "recheck", recheck.batch(), audit.PROMPT)
    pool = quality.candidates()
    checks = [verify_votes(*job) for job in quality.jobs(pool)]
    data = []
    decision = {}
    seen = set()
    for p in pool:
        k = p["id"]
        orig = p.get("parent", k)
        votes = [v[k] for v in checks if k in v]
        if len(votes) != 2 or orig in decision:
            raise ValueError(k)
        if "parent" in p:
            votes.append(repairs[orig])
        reason = eligible(p, votes)
        marks = {
            ("q", normalized(p["messages"][0]["content"])),
            ("family", p["family"]),
        }
        marks.update(("span", g) for g in grams(p["messages"][1]["content"], 9))
        if reason in ("intact", "edited"):
            if seen & marks:
                reason = "duplicate"
            else:
                seen.update(marks)
                data.append(p)
        decision[orig] = {"action": reason, "candidate": k, "votes": votes}
    ledger = []
    for r in read(OUT / "queue.jsonl"):
        k = r["id"]
        if r["route"] == "sample-test" or k in test:
            action = "evaluation"
        elif r["route"] == "prior-hold":
            action = "prior-hold"
        else:
            action = "excluded"
        if action != "excluded" and k in decision:
            raise ValueError(k)
        ledger.append({**r, **decision.get(k, {"action": action})})
    if (
        len(ledger) != 20000
        or len(decision) != 360
        or sum(r["action"] == "evaluation" for r in ledger) != 600
        or set(decision) - {r["id"] for r in ledger}
    ):
        raise ValueError("coverage")
    write(ROOT / "ledger.jsonl", ledger)
    print(Counter((r["language"], r["action"]) for r in ledger))
    export(data, ROOT / "selected")
    for lang in ("da", "en"):
        write(
            ROOT / f"stories-{lang}.jsonl",
            [{"messages": p["messages"]} for p in data if p["language"] == lang],
        )


if __name__ == "__main__":
    main()
