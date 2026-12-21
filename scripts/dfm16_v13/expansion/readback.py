"""Independently identify additions by token address and hash inherited survivors."""

import csv
import hashlib
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_qualify import loader as cpu
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.trial_check import check_packing
from scripts.dfm16_v12.trial_readback import without
from scripts.dfm16_v13.expansion import trial as t


def answer_only(e, dest, indices):
    """Probe inherited answer repairs whose prompt still points into the base."""
    if not len(indices):
        return 0
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        path = Path(tmp)
        for f in t.OUT.iterdir():
            if f.name != "metadata.json":
                (path / f.name).symlink_to(f.resolve())
        meta = load(t.OUT / "metadata.json")
        meta["training_ready"] = True
        immutable(path / "metadata.json", meta)
        ds = cpu.V1Dataset(
            cpu.V1DatasetConfig(
                seed=161205,
                dataset_path=str(path),
                batch_max_length=cpu.CAP,
                drop_last_batch=False,
                target_only=True,
                preserve_epoch_tail=True,
                rank=0,
                num_replicas=cpu.WORLD,
            )
        )
        ds.set_epoch(e)
        ds._load_dataset_before_epoch_begin()
        arrays = [t.array(dest, k) for k in cpu.FIELDS]
        base, suffix = (t.array(t.OUT, "tokens." + k) for k in ("base", "suffix"))
        return sum(cpu.check(ds, [i], arrays, base, suffix) for i in indices)


def epoch(e, proof, spans, categories, cut, limit):
    src = t.BASE / f"epoch_{e}"
    dest = t.OUT / src.name
    info = load(dest / "review.json")
    old = load(src / "review.json")
    excluded = sorted(rows(t.EXCLUSIONS), key=lambda p: p["epochs"][e])
    removed = np.array([p["epochs"][e] for p in excluded])
    if not np.array_equal(removed, t.array(t.AUDIT, f"removed-{e}")):
        raise ValueError("removal ledger")
    x = t.array(dest, "inst_start")
    positions = np.flatnonzero(x >= cut)
    ordered = positions[np.argsort(x[positions])]
    if len(positions) != len(spans) or not np.array_equal(
        positions, np.flatnonzero(t.array(dest, "resp_start") >= cut)
    ):
        raise ValueError("addition coverage")
    for i, k in enumerate([*t.FIELDS, "category_id"]):
        if i == 4 and e:
            continue
        parent = t.array(src, k)
        new = t.array(dest, k)
        if i < 4 and not np.array_equal(
            parent[removed], [p["coord"][i] for p in excluded]
        ):
            raise ValueError("old row")
        if (
            parent.dtype != new.dtype
            or len(new) != info["rows"]
            or not np.array_equal(new[ordered], categories if i == 4 else spans[:, i])
        ):
            raise ValueError(k)
        if without(parent, removed) != without(new, positions):
            raise ValueError("inherited " + k)
    ins = t.array(dest, "insertions").copy()
    old_ins = t.array(src, "insertions").copy()
    for a, skip in ((ins, positions), (old_ins, removed)):
        if np.intersect1d(a[:, 0], skip).size:
            raise ValueError("DaLA")
        a[:, 0] = a[:, 0].astype(np.int64) - skip.searchsorted(a[:, 0])
    if not np.array_equal(ins, old_ins):
        raise ValueError("DaLA identity")
    expected = np.array([old["rows"], old["tokens"], old["response_tokens"]])
    for sign, values in ((1, spans), (-1, np.array([p["coord"] for p in excluded]))):
        expected += sign * np.asarray(
            [len(values), values[:, [1, 3]].sum(), values[:, 3].sum()], dtype=np.int64
        )
    with (dest / "inventory.csv").open() as f:
        inventory = list(csv.reader(f))[1:]
    if (
        info != proof["epochs"][e]
        or [info[k] for k in ("rows", "tokens", "response_tokens")] != expected.tolist()
        or [sum(int(r[j]) for r in inventory) for j in (2, 3, 4)] != expected.tolist()
    ):
        raise ValueError("totals")
    loader = load(t.AUDIT / "loader.json")[e]
    edits = t.array(t.AUDIT, f"edited-{e}")
    if (
        not np.array_equal(edits, np.flatnonzero(x >= limit))
        or loader["epoch"] != e
        or loader["suffix_draws"] != len(edits)
        or loader["checked"] < len(edits)
        or not loader["packed_rows"]
    ):
        raise ValueError("loader")
    answers = np.flatnonzero(t.array(dest, "resp_start") >= limit)
    extra = np.setdiff1d(answers, edits, assume_unique=True)
    if answer_only(e, dest, extra) != len(extra):
        raise ValueError("answer-only repairs")
    packing = load(t.AUDIT / f"packing-{e}.json")
    check_packing(packing, t.array(t.AUDIT, f"updates-{e}"), info)
    if not np.array_equal(
        t.array(t.AUDIT, f"placement-{e}"),
        np.column_stack([positions, np.argsort(np.argsort(x[positions]))]),
    ):
        raise ValueError("placement")
    return {
        **info,
        **packing,
        "checked": loader["checked"] + len(extra),
        "answer_only": len(extra),
        "prompt_only": len(edits) + len(extra) - len(answers),
        "dala": len(ins),
    }


def main():
    proof = load(t.AUDIT / "trial.json")
    meta = load(t.OUT / "metadata.json")
    if (
        proof["parent"] != t.index.PIN
        or any(file_hash(Path(k)) != v for k, v in proof["pins"].items())
        or proof["overlap"]
        or any(
            a[k] is not False
            for a in (proof, meta)
            for k in ("training_ready", "distribution_ready")
        )
    ):
        raise ValueError("receipt")
    parent = t.parents()
    for k in (
        "tokens.base.npy",
        "chat_template.jinja",
        "token-blocks.json",
        "removal-intervals.npy",
    ):
        if not (t.BASE / k).samefile(t.OUT / k):
            raise ValueError(k)
    parts = load(t.OUT / "tokens.parts.json")
    suffix = t.array(t.OUT, "tokens.suffix")
    offset = 0
    for folder in (t.BASE, t.TOOL, t.TEXT):
        block = t.array(folder, "tokens.suffix")
        if not np.array_equal(suffix[offset : offset + len(block)], block):
            raise ValueError("suffix")
        offset += len(block)
    if (
        len(suffix) != offset
        or parts["suffix_length"] != offset
        or hashlib.sha256(suffix).hexdigest() != parts["suffix_sha256"]
    ):
        raise ValueError("suffix digest")
    limit = parts["base_length"]
    if limit != len(t.array(t.BASE, "tokens.base")):
        raise ValueError("base size")
    cut = limit + len(t.array(t.BASE, "tokens.suffix"))
    patch = t.array(t.TOOL, "rows")
    t.partition(
        t.array(t.WORK, "holds"),
        t.array(t.AUDIT, "holds"),
        t.array(t.WORK, "changes"),
        t.array(t.AUDIT, "changes"),
        patch,
        cut,
    )
    details = load(t.TEXT / f"{t.writing.NAME}-render.json")["targets"]
    spans = []
    start = cut
    for a, b in [tuple(r[-2:]) for r in patch] + [tuple(r[-2:]) for r in details]:
        spans.append([start, a, start + a, b])
        start += a + b
    if start != limit + len(suffix):
        raise ValueError("span coverage")
    folder = t.ORIGINAL / "epoch_0"
    keys = t.array(t.LOG / "eligibility", "keys")[patch[:, 0]]
    drops = t.array(t.WORK, "dropped-0")
    selected = drops[np.isin(t.array(folder, "resp_start")[drops], keys[:, 2])]
    original = np.column_stack([t.array(folder, k)[selected] for k in t.FIELDS])
    cats = {
        tuple(k): v
        for k, v in zip(original, t.array(folder, "category_id")[selected], strict=True)
    }
    categories = [int(cats[tuple(k)]) for k in keys] + [2] * len(details)
    with ThreadPoolExecutor(3) as pool:
        reports = list(
            pool.map(
                lambda e: epoch(e, proof, np.asarray(spans), categories, cut, limit),
                range(3),
            )
        )
    if (
        meta["total_length"] != round(sum(r["tokens"] for r in reports) / 3)
        or parent["packing"]["target_only"] is not True
    ):
        raise ValueError("metadata")
    result = {
        "training_ready": False,
        "distribution_ready": False,
        "trial": file_hash(t.AUDIT / "trial.json"),
        "epochs": reports,
        "epoch_ends": np.cumsum([r["updates"] for r in reports]).tolist(),
        "remaining_tools": len(t.array(t.AUDIT, "holds")),
        "all_draws": sum(r["rows"] for r in reports),
    }
    immutable(t.AUDIT / "checked.json", result)
    print(result)


if __name__ == "__main__":
    main()
