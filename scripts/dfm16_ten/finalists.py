"""Reconstruct the four votes on each exact dialogue. Keep previews isolated."""

import hashlib
import json
import re
import sys
from collections import Counter

from audit_pipeline import review
from dfm12.io import file_hash, rows
from scripts.dfm16_scale.proof import history
from scripts.dfm16_ten import contrast, ratings
from scripts.dfm16_ten import grow as w
from scripts.dfm16_ten.edition import (
    ROOT,
    export,
    immutable,
    immutable_rows,
    normalized,
)


def replay(final=False):
    w.setup()
    folder = w.DIR
    pins = {}

    def read(path, m, allowed, writer=False):
        data = history(path, m, allowed, writer)
        if final:
            if data.keys() != allowed:
                raise ValueError((path, len(allowed - data.keys())))
            pins[str(path.relative_to(ROOT))] = file_hash(path)
        return data

    path = folder / "seeds.jsonl"
    seeds = list(rows(path))
    if seeds != w.seeds():
        raise ValueError("seed change")
    pins[str(path.relative_to(ROOT))] = file_hash(path)
    byid = {p["id"]: p for p in seeds}
    pool = []
    for m, prompt, b in w.jobs(seeds):
        stamp = hashlib.sha256(
            json.dumps([b, m, prompt, review.VERSION]).encode()
        ).hexdigest()[:12]
        batch = read(
            folder / "journal" / f"{m}-{stamp}.jsonl", m, {k for k, _, _ in b}, True
        )
        for k, r in batch.items():
            if p := w.parse(byid[k], r):
                pool.append(p)
    if len({p["id"] for p in pool}) != len(pool):
        raise ValueError("duplicate ids")
    accepted = {p["id"] for p in pool}
    stats = {}
    for tag in w.RUBRICS:
        keys = {w.screen.key(p, tag): p["id"] for p in pool}
        for m in w.g.MODELS:
            path = folder / f"{tag}-{m}.jsonl"
            votes = (
                read(path, m, keys.keys())
                if final
                else {r["id"]: r for r in rows(path)}
            )
            stats[path.stem] = Counter(str(r["decision"]) for r in votes.values())
            accepted.intersection_update(
                keys[k]
                for k, r in votes.items()
                if k in keys and r["decision"] == "accept"
            )
    stats["parsed"] = Counter(p["language"] for p in pool)
    return [p for p in pool if p["id"] in accepted], stats, pins


def choose(batch):
    _, holds = ratings.results()
    seen = set()
    spans = set()
    counts = Counter()
    names = {}
    freq = Counter()
    for p in batch:
        s = p["messages"][1]["content"]
        proper = set(re.findall(r"(?<![.!?]) (?<!^)([A-ZÆØÅ][a-zæøå]{2,})\b", s))
        proper.update(
            re.findall(
                r"^(Leo|Mia|Mads|Lina|Mille|Ella|Lily|Lukas|Max|Ida|Emil|Elias|Luna|Oliver)\b",
                s,
            )
        )
        names[p["id"]] = proper
        freq.update(proper)

    def priority(p):
        f = p["messages"][2]["content"]
        return (
            bool(re.search(r"[,.:!?][”«]", f)),
            max((freq[n] for n in names[p["id"]]), default=0) // 120,
            p["task"] == "quote",
            p["id"],
        )

    for p in sorted(batch, key=priority):
        q, s, f, _a = [m["content"] for m in p["messages"]]
        words = w.c.words(s)
        keys = [
            ("family", p["family"]),
            ("prompt", normalized(q)),
            ("start", tuple(words[:6])),
            ("end", tuple(words[-6:])),
        ]
        if p["task"] != "title":
            keys.append(("follow", normalized(f)))
        grams = w.c.grams(s, 9)
        if p["id"] in holds or seen.intersection(keys) or spans & grams:
            continue
        if counts[p["language"]] >= 10000:
            continue
        seen.update(keys)
        spans.update(grams)
        counts[p["language"]] += 1
        yield p


def main(mode):
    pool, stats, pins = replay(mode == "export")
    batch = list(choose(pool))
    print(
        stats,
        Counter((p["language"], p["author"]) for p in pool),
        Counter((p["language"], p["task"]) for p in batch),
    )
    if mode == "draw":
        contrast.draw(
            sys.argv[2],
            {l: [p for p in batch if p["language"] == l] for l in ["da", "en"]},
            int(sys.argv[3]),
        )
    if mode != "export":
        return
    if len(batch) != 20000:
        raise ValueError("shortfall")
    for l in ["da", "en"]:
        immutable_rows(
            ROOT / f"stories-{l}.jsonl",
            [{"messages": p["messages"]} for p in batch if p["language"] == l],
        )
    path = ROOT / "selection.jsonl"
    immutable_rows(path, batch)
    for r in ratings.results()[0].values():
        pins.update({"editorial/" + k: v for k, v in r["pins"].items()})
    immutable(
        ROOT / "selection.json",
        {
            "pins": pins,
            "packets": file_hash(path),
            "stats": stats,
            "training_ready": False,
            "distribution_ready": False,
        },
    )
    export(batch, ROOT / "story-preview")


if __name__ == "__main__":
    main(sys.argv[1])
