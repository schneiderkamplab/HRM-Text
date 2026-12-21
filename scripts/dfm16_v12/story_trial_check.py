"""Independently remove the insertions and compare every inherited index."""

import argparse
import csv
import hashlib
import io

import numpy as np

from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12.story_trial import EDITION, ROOT, inventory, load, paths
from scripts.dfm16_v12.trial_check import check_packing
from scripts.dfm16_v12.trial_readback import without


def undo(indices, positions):
    if np.intersect1d(indices, positions).size:
        raise ValueError("overlapping insertions")
    return indices - positions.searchsorted(indices)


def main(stage, editorial=None):
    prior, source, audit, out = paths(stage, editorial)
    trial = read(audit / "trial.json")
    meta = read(out / "metadata.json")
    render = read(ROOT / f"{EDITION}-render.json")
    if (
        trial["training_ready"] is not False
        or meta["training_ready"] is not False
        or trial["parent"] != sha(prior / "checked.json")
        or trial["proof"] != sha(ROOT / f"{EDITION}-proof.json")
        or trial["loader"] != sha(audit / "loader.json")
        or meta["total_length"] != round(sum(r["tokens"] for r in trial["epochs"]) / 3)
    ):
        raise ValueError("trial provenance")
    old = load(source, "tokens.suffix")
    suffix = load(out, "tokens.suffix")
    parts = read(out / "tokens.parts.json")
    buf = io.BytesIO()
    np.save(buf, suffix[len(old) :])
    if (
        hashlib.sha256(buf.getvalue()).hexdigest() != render["tokens_sha256"]
        or not np.array_equal(old, suffix[: len(old)])
        or parts["suffix_length"] != len(suffix)
        or hashlib.sha256(suffix).hexdigest() != parts["suffix_sha256"]
    ):
        raise ValueError("suffix")
    cut = parts["base_length"] + len(old)
    a, b, c = np.array([t[2:] for t in render["targets"]]).T
    expected = [cut + a, b, cut + a + b, c, np.full(len(a), 2)]
    pins = {}
    for e in range(3):
        src, dest = source / f"epoch_{e}", out / f"epoch_{e}"
        info = read(dest / "review.json")
        pos, order = load(audit, f"stories-{e}").T
        if (
            not np.array_equal(np.sort(order), np.arange(len(a)))
            or info != trial["epochs"][e]
        ):
            raise ValueError("coverage")
        for field, v in zip([*FIELDS, "category_id"], expected, strict=True):
            if field == "category_id" and e:
                continue
            x, y = load(src, field), load(dest, field)
            if (
                x.dtype != y.dtype
                or len(y) != info["rows"]
                or not np.array_equal(y[pos], v[order])
                or without(y, pos) != hashlib.sha256(x).hexdigest()
            ):
                raise ValueError(field)
            if field.endswith("_start") and x.max() >= cut:
                raise ValueError("unexpected suffix reference")
        ins = load(dest, "insertions").copy()
        ins[:, 0] = undo(ins[:, 0], pos)
        edited = load(audit, f"edited-{e}")
        report = read(audit / "loader.json")[e]
        if (
            not np.array_equal(ins, load(src, "insertions"))
            or not np.array_equal(
                undo(np.setdiff1d(edited, pos), pos), load(prior, f"edited-{e}")
            )
            or not np.all(np.isin(pos, edited))
            or len(edited) != len(np.unique(edited))
            or report["epoch"] != e
            or report["suffix_draws"] != len(edited)
            or report["checked"] < len(edited)
        ):
            raise ValueError("draws")
        with (dest / "inventory.csv").open() as f:
            records = list(csv.reader(f))
        with (src / "inventory.csv").open() as f:
            parent = list(csv.reader(f))
        if records != parent + [
            list(map(str, r)) for r in inventory(render["targets"])
        ] or any(
            sum(int(r[j]) for r in records[1:]) != info[k]
            for j, k in enumerate(("rows", "tokens", "response_tokens"), 2)
        ):
            raise ValueError("inventory")
        check_packing(
            read(audit / f"packing-{e}.json"), load(audit, f"updates-{e}"), info
        )
        print(e, report, flush=True)
    for folder, files in [
        (out, [*out.glob("epoch_*/*"), *out.glob("*.*")]),
        (audit, audit.iterdir()),
    ]:
        for f in files:
            if f.is_file() and f.name not in ("tokens.base.npy", "checked.json"):
                pins[str(f)] = sha(f)
    immutable(
        audit / "checked.json",
        {"training_ready": False, "targets": len(a), "hashes": pins},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.editorial)
