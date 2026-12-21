"""Reconcile the stable stream and the shuffled insertions separately."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm16_final.overlap import FIELDS, array, norm, patterns
from scripts.dfm16_rescue import build, variety
from scripts.dfm16_rescue.mix import AUDIT, DEST, ROOT, prior
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.trial_readback import without
from scripts.dfm16_v13.experiment import reference


def placement(audit, folder, e, n):
    pos, order = array(audit, f"placement-{e}").T
    if (
        len(pos) != n
        or not np.array_equal(np.sort(order), np.arange(n))
        or np.any(np.diff(pos) <= 0)
    ):
        raise ValueError("placement")
    ordered = pos[np.argsort(order)]
    if not np.all(np.diff(array(folder, "inst_start")[ordered].astype("i8")) > 0):
        raise ValueError("sequence")
    return pos, ordered


def epoch(e):
    old = prior.DEST / f"epoch_{e}"
    new = DEST / old.name
    pos1, ord1 = placement(prior.AUDIT, old, e, 3483)
    pos2, ord2 = placement(AUDIT, new, e, 4085)
    hashes = {}
    for key in [*FIELDS, *(["category_id"] if e == 0 else [])]:
        a, b = array(old, key), array(new, key)
        hashes[key] = without(a, pos1)
        if (
            a.dtype != b.dtype
            or len(b) != len(a) + 602
            or not np.array_equal(a[ord1], b[ord2[:3483]])
            or hashes[key] != without(b, pos2)
        ):
            raise ValueError(key)
    a, b = load(old / "review.json"), load(new / "review.json")
    for key, diff in [("rows", 602), ("tokens", 87053), ("response_tokens", 34155)]:
        if b[key] - a[key] != diff:
            raise ValueError(key)
    return {"epoch": e, "unchanged": a["rows"], "added": 602, "streams": hashes}


def main():
    old = array(prior.DEST, "tokens.suffix")
    new = array(DEST, "tokens.suffix")
    if not np.array_equal(old, new[: len(old)]) or not np.array_equal(
        new[len(old) :], array(variety.FOLDER / "selected", "tokens.suffix")
    ):
        raise ValueError("suffix")
    if file_hash(prior.LEDGER) != file_hash(ROOT / "holds.jsonl"):
        raise ValueError("exclusions")
    stories = build.read(variety.FOLDER / "selected/edition-packets.jsonl")
    fo = build.read(prior.FOLDER / "edition-packets.jsonl")[1482:]
    machine = patterns(fo)
    if len(fo) != 1467 or any(
        next(machine.iter(norm(m["content"])), None) is not None
        for r in stories
        for m in r["messages"]
    ):
        raise ValueError("Faroese passage reuse")
    oldstories = reference()
    if len({r["family"] for r in stories + oldstories}) != 395:
        raise ValueError("reference family")
    fresh = [
        {"messages": [{"content": m} for m in r]}
        for r in build.read(build.OUT / "next-blind.jsonl")[:200]
    ]
    for group in (oldstories, build.read(build.OUT / "reviewed.jsonl")[600:], fresh):
        prior_spans = {
            g for r in group for g in build.grams(r["messages"][1]["content"], 9)
        }
        if any(
            prior_spans & build.grams(p["messages"][1]["content"], 9) for p in stories
        ):
            raise ValueError("overlap")
    with ThreadPoolExecutor(3) as pool:
        result = list(pool.map(epoch, range(3)))
    immutable(
        ROOT / "delta.json",
        {
            "epochs": result,
            "faroese_hits": 0,
            "comparison_stories": 694,
            "shared_nine_word_spans": 0,
            "prior": file_hash(prior.AUDIT / "checked.json"),
            "checked": file_hash(AUDIT / "checked.json"),
        },
    )


if __name__ == "__main__":
    main()
