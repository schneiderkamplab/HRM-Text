"""Reconcile each epoch directly to the frozen ten trial, independent of the v13 build."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_final.overlap import BASE, FIELDS, PRIOR, ROOT, array
from scripts.dfm16_final.trial import AUDIT, DEST
from scripts.dfm16_scale.backing import OUT
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.trial_readback import without


def epoch(e):
    old = PRIOR / f"epoch_{e}"
    new = DEST / old.name
    cut = load(OUT / "preflight.json")["cut"]
    changes = {
        r["id"]: r["coord"]
        for r in rows(ROOT / "choices.jsonl")
        if r["action"] == "swap"
    }
    swap = []
    for r in rows(ROOT / f"overlap-{e}.jsonl"):
        for k in r["matches"]:
            if k in changes:
                if changes.pop(k) != r["coord"]:
                    raise ValueError("coordinate")
                swap.append(r)
    if changes or len(swap) != 1467:
        raise ValueError("coverage")
    ids = np.array([p["row"] for p in swap])
    coords = np.array([p["coord"] for p in swap])
    oldpos = np.flatnonzero(array(old, "inst_start") >= cut)
    newpos = np.flatnonzero(array(new, "inst_start") >= cut)
    if len(oldpos) != 2016 or len(newpos) != 3483:
        raise ValueError("edition size")
    skip = np.sort(np.r_[ids, oldpos])
    hashes = {}
    for j, key in enumerate([*FIELDS, *(["category_id"] if e == 0 else [])]):
        a, b = array(old, key), array(new, key)
        if j < 4 and not np.array_equal(a[ids], coords[:, j]):
            raise ValueError("old draw")
        if not np.array_equal(
            a[oldpos][np.argsort(array(old, "inst_start")[oldpos])],
            b[newpos][np.argsort(array(new, "inst_start")[newpos])][: len(oldpos)],
        ):
            raise ValueError("prior edition")
        hashes[key] = without(a, skip)
        if len(a) != len(b) or hashes[key] != without(b, newpos):
            raise ValueError(key)
    before = load(old / "review.json")
    after = load(new / "review.json")
    for key, fields in [("tokens", [1, 3]), ("response_tokens", [3])]:
        added = sum(
            int(array(new, FIELDS[j])[newpos].sum())
            - int(array(old, FIELDS[j])[oldpos].sum())
            for j in fields
        )
        if after[key] != before[key] + added - int(coords[:, fields].sum()):
            raise ValueError(key)
    return {
        "epoch": e,
        "unchanged": after["rows"] - len(ids),
        "swaps": len(ids),
        "streams": hashes,
    }


def main():
    old = array(PRIOR, "tokens.suffix")
    if not np.array_equal(old, array(DEST, "tokens.suffix")[: len(old)]):
        raise ValueError("suffix")
    with ThreadPoolExecutor(3) as pool:
        result = list(pool.map(epoch, range(3)))
    immutable(
        ROOT / "delta.json",
        {
            "epochs": result,
            "prior": file_hash(BASE / "ten-trial-01/checked.json"),
            "checked": file_hash(AUDIT / "checked.json"),
        },
    )


if __name__ == "__main__":
    main()
