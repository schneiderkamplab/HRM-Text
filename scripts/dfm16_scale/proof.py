"""Offline cross-checks of every writer attempt, model, input hash and plain review."""

import hashlib
import json
from collections import Counter

from audit_pipeline import review
from dfm12.io import file_hash, rows
from scripts.dfm16_scale import contextual, screen, select, variety
from scripts.dfm16_scale import generate as g
from scripts.dfm16_scale.generate import MODELS, ROOT
from scripts.dfm16_story_calibration import immutable, immutable_rows


def jobs(data):
    for l, n in (("da", 2600), ("en", 1900)):
        for m in MODELS:
            selected = [
                p
                for p in data
                if p["language"] == l and p["author"] == m and int(p["id"][3:]) < n
            ]
            yield m, g.PROMPT, selected
    for start, da, en in [(2600, 1150, 450)]:
        selected = sorted(
            variety.extra(data, "da", start, da) + variety.extra(data, "en", start, en),
            key=lambda p: p["id"][3:],
        )
        yield MODELS[1], variety.PROMPT, selected
    yield MODELS[1], contextual.PROMPT, contextual.batch(data)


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
    if data != g.seeds():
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
    selected, held = select.choose(clean, g.prior(), g.w.exp.reference())
    report = {
        "pins": pins,
        "prior": file_hash(g.OLD),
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
    if report["selected"] != {"da": 1000, "en": 1000}:
        raise ValueError("more stories required")
    immutable_rows(ROOT / "selection.jsonl", data)
    report["packets"] = file_hash(ROOT / "selection.jsonl")
    immutable(ROOT / "selection.json", report)


if __name__ == "__main__":
    main()
