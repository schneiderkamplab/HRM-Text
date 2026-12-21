"""Reconstruct the final index directly from v11 and independently ranked sparse edits."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v7.census import BASE as ORIGINAL
from scripts.dfm16_v7.census import LOG
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12.label_overlay import inputs
from scripts.dfm16_v12.retained import BASE, OUT, load
from scripts.dfm16_v12.seal import DEST, PATCH, TOOLS, WORK
from scripts.dfm16_v12.story_trial import EDITION, ROOT, VERSION
from scripts.dfm16_v12.unique import P


def lift(ranks, insertions):
    if np.any(np.diff(insertions) <= 0) or np.any(insertions < 0):
        raise ValueError("invalid insertions")
    gaps = insertions - np.arange(len(insertions))
    return ranks + gaps.searchsorted(ranks, side="right")


def compare(old, new, drops, edits, values, insertions, added, chunk=2_000_000):
    if (
        len(old) - len(drops) + len(insertions) != len(new)
        or old.dtype != new.dtype
        or not np.array_equal(new[insertions], added)
    ):
        raise ValueError("insertion values")
    for pos, n in ((drops, len(old)), (edits, len(old)), (insertions, len(new))):
        if len(pos) and (pos[0] < 0 or pos[-1] >= n or np.any(np.diff(pos) <= 0)):
            raise ValueError("invalid ranks")
    if len(edits) != len(values) or np.intersect1d(drops, edits).size:
        raise ValueError("edit coverage")
    for start in range(0, len(old), chunk):
        end = min(start + chunk, len(old))
        lo, hi = drops.searchsorted([start, end])
        left, right = lift(np.array([start - lo, end - hi]), insertions)
        if start == 0:
            left = 0
        a, b = insertions.searchsorted([left, right])
        x, y = edits.searchsorted([start, end])
        expected = old[start:end].copy()
        expected[edits[x:y] - start] = values[x:y]
        if not np.array_equal(
            np.delete(expected, drops[lo:hi] - start),
            np.delete(new[left:right], insertions[a:b] - left),
        ):
            raise ValueError(("survivor mismatch", start))


def recover(e, patch, cut, drops):
    prior = load(P, f"dropped-{e}")
    current = load(WORK, f"dropped-{e}")
    restored = np.setdiff1d(prior, current)
    if len(prior) - len(current) != len(restored) or len(restored) != len(patch):
        raise ValueError("restored ranks")
    original = ORIGINAL / f"epoch_{e}"
    keys = load(LOG / "eligibility", "keys")[patch[:, 0]]
    lookup = {tuple(key): i for i, key in enumerate(keys)}
    raw = np.column_stack([load(original, k)[restored] for k in FIELDS])
    order = [lookup[tuple(k)] for k in raw]
    if sorted(order) != list(range(len(patch))):
        raise ValueError("original identity")
    before = restored - prior.searchsorted(restored)
    positions = before - drops.searchsorted(before) + np.arange(len(restored))
    a, b, c = patch[order, 5:].T
    values = [a + cut, b, a + cut + b, c]
    if e == 0:
        values.append(load(original, "category_id")[restored])
    return positions, values


def check_epoch(e, out, excluded, patch, labels, story, cut, story_cut):
    folder = f"epoch_{e}"
    old = BASE / folder
    new = out / folder
    drops = np.array(excluded["indices"], dtype=np.int64)
    positions, values = recover(e, patch, cut, drops)
    rng = np.random.default_rng(16121500 + e)
    size = len(load(old, "inst_start")) - len(drops) + len(patch) + len(story)
    s = np.sort(rng.choice(size, len(story), replace=False))
    a, b, c = story[rng.permutation(len(s))].T
    additions = [story_cut + a, b, story_cut + a + b, c, np.full(len(s), 2)]
    all_positions = np.r_[lift(positions, s), s]
    order = all_positions.argsort()
    ranks = all_positions[order]
    repairs = labels[labels[:, 7 + e].argsort()]
    edits = repairs[:, 7 + e]
    a, b, c = repairs[:, 4:7].T
    a = a + cut + int(patch[:, 6:].sum())
    changes = [a, b, a + b, c]
    names = list(FIELDS) + (["category_id"] if not e else [])
    for i, k in enumerate(names):
        source = load(old, k)
        if i < 4 and not np.array_equal(source[edits], repairs[:, i]):
            raise ValueError("label source")
        compare(
            source,
            load(new, k),
            drops,
            edits,
            changes[i] if i < 4 else source[edits],
            ranks,
            np.r_[values[i], additions[i]][order],
        )
    dala = load(old, "insertions").copy()
    if np.intersect1d(dala[:, 0], drops).size:
        raise ValueError("DaLA withdrawal")
    dala[:, 0] = lift(dala[:, 0] - drops.searchsorted(dala[:, 0]), ranks)
    if not np.array_equal(dala, load(new, "insertions")):
        raise ValueError("DaLA sequence")
    return {
        "epoch": e,
        "rows": size,
        "tools": len(patch),
        "stories": len(story),
        "removed": len(drops),
        "labels_repaired": len(edits),
        "dala": len(dala),
    }


def main():
    version, boxed = VERSION.split("_boxed_")
    proof = read(OUT / f"exclusions-{version}.json")
    patch = load(TOOLS / PATCH, "rows")
    labels, repairs, _ = inputs(boxed, version)
    story = np.array([t[2:] for t in read(ROOT / f"{EDITION}-render.json")["targets"]])
    cut = len(load(BASE, "tokens.base")) + len(load(BASE, "tokens.suffix"))
    story_cut = cut + int(patch[:, 6:].sum()) + len(repairs)
    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(
                lambda e: check_epoch(
                    e, DEST, proof["epochs"][e], patch, labels, story, cut, story_cut
                ),
                range(3),
            )
        )
    if [r["rows"] for r in results] != [
        r["rows"] for r in read(DEST / "validated.json")["epochs"]
    ]:
        raise ValueError("receipt lengths")
    immutable(
        TOOLS / "final-readback.json",
        {
            "training_ready": False,
            "qualification": sha(DEST / "validated.json"),
            "epochs": results,
        },
    )
    print(results)


if __name__ == "__main__":
    main()
