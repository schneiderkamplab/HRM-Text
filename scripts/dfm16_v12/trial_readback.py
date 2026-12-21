"""Read back trial rows independently of the builder's projection arithmetic."""

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import digest
from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12 import label_overlay, trial_inputs
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.retained import BASE, OUT, load


def without(values, skip):
    if np.any(skip < 0) or np.any(skip >= len(values)) or np.any(skip[1:] <= skip[:-1]):
        raise ValueError("invalid exclusion indices")
    h = hashlib.sha256()
    for start in range(0, len(values), 2000000):
        batch = values[start : start + 2000000]
        lo, hi = skip.searchsorted([start, start + len(batch)])
        if hi > lo:
            batch = np.delete(batch, skip[lo:hi] - start)
        h.update(batch)
    return h.hexdigest()


def verify_epoch(e, path, proof, patch, labels):
    folder = f"epoch_{e}"
    prior = BASE / folder
    current = path / folder
    excluded = proof["epochs"][e]
    skipped = np.array(excluded["indices"], dtype=np.int64)
    old = read(prior / "review.json")
    now = read(current / "review.json")
    start = len(load(BASE, "tokens.base")) + len(load(BASE, "tokens.suffix"))
    boundary = start + int(patch[:, 6:].sum())
    a = load(current, "inst_start")
    x = load(current, "resp_start")
    additions = np.flatnonzero((a >= start) & (a < boundary))
    responses = np.flatnonzero((x >= start) & (x < boundary))
    changed = np.flatnonzero(a >= boundary)
    if not np.array_equal(changed, np.flatnonzero(x >= boundary)) or len(
        changed
    ) != len(labels):
        raise ValueError("unexpected label repairs")
    ordered = labels[labels[:, 7 + e].argsort()]
    ranks = ordered[:, 7 + e]
    if not np.array_equal(
        ranks - skipped.searchsorted(ranks), changed - additions.searchsorted(changed)
    ):
        raise ValueError("repair order")
    starts = boundary + ordered[:, 4]
    expected = np.column_stack(
        [starts, ordered[:, 5], starts + ordered[:, 5], ordered[:, 6]]
    )
    delta = int((labels[:, 6] - labels[:, 3]).sum())
    if len(additions) != len(patch) or not np.array_equal(additions, responses):
        raise ValueError("mixed exposure")
    inherited = {}
    added = []
    for field in list(FIELDS) + (["category_id"] if e == 0 else []):
        a, b = load(prior, field), load(current, field)
        if a.dtype != b.dtype or len(a) - len(skipped) != len(b) - len(additions):
            raise ValueError("array shape")
        old_skip = skipped
        new_skip = additions
        if field in FIELDS:
            i = list(FIELDS).index(field)
            if not np.array_equal(a[ranks], ordered[:, i]) or not np.array_equal(
                b[changed], expected[:, i]
            ):
                raise ValueError("repair mismatch")
            old_skip = np.sort(np.concatenate([skipped, ranks]))
            new_skip = np.sort(np.concatenate([additions, changed]))
        inherited[field] = without(a, old_skip)
        if inherited[field] != without(b, new_skip):
            raise ValueError(("changed survivors", e, field))
        if field in FIELDS:
            added.append(b[additions])
    order = np.argsort(added[0])
    offset, n, y = patch[:, 5:].T
    if not np.array_equal(
        np.column_stack(added)[order],
        np.column_stack([start + offset, n, start + offset + n, y]),
    ):
        raise ValueError("patch mismatch")
    for field, amount, removed in [
        ("rows", len(patch), len(skipped)),
        ("tokens", int((n + y).sum()) + delta, excluded["tokens"]),
        ("response_tokens", int(y.sum()) + delta, excluded["labels"]),
    ]:
        if now[field] != old[field] + amount - removed:
            raise ValueError(field)
    original = load(prior, "insertions")
    final = load(current, "insertions")
    if not np.array_equal(original[:, 1:], final[:, 1:]) or not np.array_equal(
        original[:, 0] - skipped.searchsorted(original[:, 0]),
        final[:, 0] - additions.searchsorted(final[:, 0]),
    ):
        raise ValueError("DaLA order")
    return {
        "epoch": e,
        "inherited": old["rows"] - len(skipped) - len(changed),
        **(
            {"label_repairs": len(changed), "label_delta": delta}
            if len(changed)
            else {}
        ),
        "added": len(additions),
        "excluded": len(skipped),
        "survivor_hashes": inherited,
        "rows": now["rows"],
    }


def main(stage, version, boxed=None, math_screened=False, editorial=None):
    folder, trial_stage = trial_inputs.variant(stage, math_screened, editorial)
    tag = version if not boxed else f"{version}_boxed_{boxed}"
    path = BASE.parent / f"sampled_dfm16_v12_{trial_stage}_{tag}_trial"
    root = Q / stage / folder
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify as verify_editorial

        verify_editorial(root)
    elif math_screened:
        trial_inputs.verify_math(root, stage)
    audit = root / f"trial-{tag}"
    patch = root / ("patch-831258" if stage == "initial" else "patch-493980")
    proof = read(OUT / f"exclusions-{version}.json")
    if (
        digest(proof)[:16] != version
        or read(path / "metadata.json")["training_ready"]
        or sha(patch / "rows.npy") != read(patch / "loader.json")["indices_sha256"]
    ):
        raise ValueError("identity")
    data = load(patch, "rows")
    labels = np.empty((0, 10), dtype=np.int64)
    if boxed:
        labels, tokens, pin = label_overlay.inputs(boxed, version)
        receipt = read(audit / "labels.json")
        suffix = load(path, "tokens.suffix")
        old = load(BASE, "tokens.suffix")
        if (
            receipt["union"] != pin
            or receipt["tokens"] != sha(path / "tokens.suffix.npy")
            or not np.array_equal(suffix[: len(old)], old)
            or not np.array_equal(
                suffix[len(old) : -len(tokens)], load(patch, "tokens.suffix")
            )
            or not np.array_equal(suffix[-len(tokens) :], tokens)
        ):
            raise ValueError("suffix readback")
    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(lambda e: verify_epoch(e, path, proof, data, labels), range(3))
        )
    immutable(
        audit / "readback.json",
        {
            "training_ready": False,
            "epochs": results,
            "proposal": digest(proof),
            "patch": sha(patch / "rows.npy"),
        },
    )
    print([r["rows"] for r in results])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("version")
    parser.add_argument("--boxed")
    parser.add_argument("--math-screened", action="store_true")
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.version, args.boxed, args.math_screened, args.editorial)
