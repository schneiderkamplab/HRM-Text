"""Freeze random editorial samples without author, score, provenance or decision labels."""

import random
import sys

from dfm12.io import rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten import select as s
from scripts.dfm16_ten.stories import ROOT, screen


def sample(round_id, n, controls):
    screen.ROOT = ROOT
    dest = ROOT / "editorial"
    dest.mkdir(exist_ok=True)
    prior = {p["id"] for f in dest.glob("key-*.jsonl") for p in rows(f)}
    votes = s.ballots()
    seeds = {p["id"]: p for p in rows(ROOT / "seeds.jsonl")}
    keep = []
    reject = []
    for p in screen.stream(seeds):
        v = [votes.get((m, s.key(p, t))) for m in s.MODELS for t in s.RUBRICS]
        if None in v:
            continue
        if screen.c.grams(seeds[p["seed_id"]]["seed"], 9) & screen.c.grams(
            s.content(p, 1), 9
        ):
            continue
        (reject if "reject" in v else keep).append(p)
    selected, _ = s.choose(
        keep, list(rows(s.OLD / "selection.jsonl")), s.w.exp.reference()
    )
    rng = random.Random("reader-" + round_id)
    batch = []
    for lang in ["da", "en"]:
        for status, pool, size in [
            ("pass", selected[2000:], n),
            ("fail", reject, controls),
        ]:
            candidates = sorted(
                [p for p in pool if p["language"] == lang and p["id"] not in prior],
                key=lambda p: p["id"],
            )
            for p in rng.sample(candidates, size):
                batch.append((p, status, len(candidates)))
    rng.shuffle(batch)
    immutable_rows(
        dest / f"key-{round_id}.jsonl",
        [
            {
                "id": p["id"],
                "language": p["language"],
                "status": status,
                "pool": size,
                "author": p["author"],
                "task": p["task"],
            }
            for p, status, size in batch
        ],
    )
    immutable_rows(
        dest / f"blind-{round_id}.jsonl",
        [[m["content"] for m in p["messages"]] for p, _, _ in batch],
    )


if __name__ == "__main__":
    sample(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
