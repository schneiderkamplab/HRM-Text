"""Offline cross-checks of every writer attempt, model, input hash and plain review."""

import hashlib
import json
from collections import Counter

from audit_pipeline import review
from dfm12.io import file_hash, rows
from scripts.dfm16_scale import generate as g
from scripts.dfm16_scale.generate import MODELS
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten import select
from scripts.dfm16_ten.stories import OLD, PROMPT, ROOT, batches, screen


def jobs(data):
    for args in [(1000, 30000, 24000)]:
        for model, batch in batches(data, *args):
            yield model, PROMPT, batch


def history(path, m, allowed, writer=False):
    last = {}
    for r in rows(path):
        k = r["id"]
        prev = last.get(k)
        if (
            k not in allowed
            or r["model"] != m
            or r["attempt"] != (2 if prev else 1)
            or prev
            and (prev["attempt"] != 1 or prev["decision"] is not None)
        ):
            raise ValueError((path, k))
        if writer:
            if r["decision"] is not None and (
                r["finish"] != "stop"
                or not r["raw"].strip()
                or r["decision"] != r["raw"]
            ):
                raise ValueError("writer")
        elif (
            r["decision"] not in (None, "accept", "reject") or r["expected"] is not None
        ):
            raise ValueError("review")
        last[k] = r
    return last


def replay():
    data = list(rows(ROOT / "seeds.jsonl"))
    if len(data) != 108000 or len({p["family"] for p in data}) != len(data):
        raise ValueError("seeds")
    pins = {"seeds.jsonl": file_hash(ROOT / "seeds.jsonl")}
    pool = []
    attempts = Counter()
    for model, prompt, batch in jobs(data):
        stamp = hashlib.sha256(
            json.dumps([g.items(batch), model, prompt, review.VERSION]).encode()
        ).hexdigest()[:12]
        path = ROOT / "journal" / f"{model}-{stamp}.jsonl"
        pins[str(path.relative_to(ROOT))] = file_hash(path)
        keys = {p["id"] for p in batch}
        last = history(path, model, keys, True)
        if set(last) != keys:
            raise ValueError(("writer coverage", len(last), len(keys)))
        for p in batch:
            attempts[p["language"]] += 1
            r = screen.parse({**p, "form": p["form"].split("\n")[0]}, last[p["id"]])
            if r:
                pool.append(r)
    if len({r["id"] for r in pool}) != len(pool):
        raise ValueError("duplicate")
    votes = {}
    for tag in screen.RUBRICS:
        keys = {screen.key(p, tag) for p in pool}
        for m in MODELS:
            path = ROOT / f"{tag}-{m}.jsonl"
            pins[path.name] = file_hash(path)
            last = history(path, m, keys)
            if set(last) != keys:
                raise ValueError(("review coverage", tag, m, len(last), len(keys)))
            votes.update({(m, k): r["decision"] for k, r in last.items()})
    keep = [
        p
        for p in pool
        if all(
            votes[m, screen.key(p, t)] == "accept"
            for t in screen.RUBRICS
            for m in MODELS
        )
    ]
    lookup = {s["id"]: s for s in data}
    for p in keep:
        seed = lookup[p["seed_id"]]
        if screen.c.grams(seed["seed"], 9) & screen.c.grams(select.content(p, 1), 9):
            p["echo"] = True
    clean = [p for p in keep if not p.get("echo")]
    selected, held = select.choose(
        clean, list(rows(OLD / "selection.jsonl")), g.w.exp.reference()
    )
    report = {
        "pins": pins,
        "prior": file_hash(OLD / "selection.jsonl"),
        "attempts": attempts,
        "parsed": Counter(p["language"] for p in pool),
        "accepted_reviews": Counter(p["language"] for p in keep),
        "echoes": len(keep) - len(clean),
        "held": Counter(held.values()),
        "selected": Counter(p["language"] for p in selected),
    }
    print({k: v for k, v in report.items() if k != "pins"})
    return selected, report


def main():
    data, report = replay()
    if report["selected"] != {"da": 10000, "en": 10000}:
        raise ValueError("more stories required")
    for lang in ("da", "en"):
        batch = [{"messages": p["messages"]} for p in data if p["language"] == lang]
        if any(len(p["messages"]) != 4 for p in batch):
            raise ValueError("turns")
        immutable_rows(ROOT / f"stories-{lang}.jsonl", batch)
    immutable_rows(ROOT / "selection.jsonl", data)
    report["packets"] = file_hash(ROOT / "selection.jsonl")
    immutable(ROOT / "selection.json", report)


if __name__ == "__main__":
    main()
