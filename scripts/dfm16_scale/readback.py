"""Recompute row, label, order, span and packing coverage independently of placement."""

import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm16_scale.trial import (
    AUDIT,
    DEST,
    FIELDS,
    FOLDER,
    T,
    array,
    inputs,
    parent,
    removal,
)
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.trial_check import check_packing
from scripts.dfm16_v12.trial_readback import without


def epoch(e, spans, proof, parts):
    src = T / f"epoch_{e}"
    dest = DEST / src.name
    info = load(dest / "review.json")
    old = load(src / "review.json")
    removed, _ = removal(e)
    a = array(dest, "inst_start")
    x = array(dest, "resp_start")
    cut = parent()["cut"]
    pos = np.flatnonzero(a >= cut)
    ordered = pos[np.argsort(a[pos])]
    if not np.array_equal(pos, np.flatnonzero(x >= cut)) or len(pos) != len(spans):
        raise ValueError("addition coverage")
    for j, k in enumerate([*FIELDS, "category_id"]):
        if j == 4 and e:
            continue
        origin = array(src, k)
        new = array(dest, k)
        if (
            new.dtype != origin.dtype
            or len(new) != info["rows"]
            or not np.array_equal(new[ordered], spans[:, j])
            or without(origin, removed) != without(new, pos)
        ):
            raise ValueError(k)
    before = array(src, "insertions").copy()
    after = array(dest, "insertions").copy()
    for ins, skip in [(before, removed), (after, pos)]:
        if np.intersect1d(ins[:, 0], skip).size:
            raise ValueError("DaLA")
        ins[:, 0] = ins[:, 0].astype("i8") - skip.searchsorted(ins[:, 0])
    if not np.array_equal(before, after):
        raise ValueError("insertion identity")
    b, y = [int(array(src, k)[removed].sum()) for k in ("inst_len", "resp_len")]
    expected = [
        old["rows"] - len(removed) + len(spans),
        old["tokens"] - b - y + int(spans[:, [1, 3]].sum()),
        old["response_tokens"] - y + int(spans[:, 3].sum()),
    ]
    with (dest / "inventory.csv").open() as f:
        inv = list(csv.reader(f))[1:]
    if (
        info != proof["epochs"][e]
        or expected != [info[k] for k in ("rows", "tokens", "response_tokens")]
        or expected != [sum(int(r[j]) for r in inv) for j in (2, 3, 4)]
    ):
        raise ValueError("totals")
    packing = load(AUDIT / f"packing-{e}.json")
    check_packing(packing, array(AUDIT, f"updates-{e}"), info)
    loader = load(AUDIT / "loader.json")[e]
    edits = array(AUDIT, f"edited-{e}")
    limit = parts["base_length"]
    if (
        not np.array_equal(
            edits, np.union1d(np.flatnonzero(a >= limit), np.flatnonzero(x >= limit))
        )
        or loader["checked"] != len(edits)
        or loader["suffix_draws"] != len(edits)
        or not loader["packed_rows"]
        or loader["epoch"] != e
    ):
        raise ValueError("loader")
    return {**info, **packing, "checked": len(edits), "dala": len(after)}


def main():
    proof = load(AUDIT / "trial.json")
    meta = load(DEST / "metadata.json")
    if (
        any(file_hash(Path(k)) != v for k, v in proof["pins"].items())
        or proof["overlap"]
        or any(
            d[k] is not False
            for d in (proof, meta)
            for k in ("training_ready", "distribution_ready")
        )
    ):
        raise ValueError("proof")
    for name in (
        "tokens.base.npy",
        "chat_template.jinja",
        "removal-intervals.npy",
        "token-blocks.json",
    ):
        if not (DEST / name).samefile(T / name):
            raise ValueError(name)
    parts = load(DEST / "tokens.parts.json")
    suffix = array(DEST, "tokens.suffix")
    cut = parent()["cut"] - parts["base_length"]
    if (
        parts["base_length"] != len(array(T, "tokens.base"))
        or len(suffix) != parts["suffix_length"]
        or hashlib.sha256(suffix).hexdigest() != parts["suffix_sha256"]
        or not np.array_equal(suffix[:cut], array(T, "tokens.suffix")[:cut])
        or not np.array_equal(suffix[cut:], array(FOLDER, "tokens.suffix"))
    ):
        raise ValueError("suffix")
    spans, _ = inputs()
    with ThreadPoolExecutor(3) as pool:
        reports = list(pool.map(lambda e: epoch(e, spans, proof, parts), range(3)))
    if meta["total_length"] != round(sum(r["tokens"] for r in reports) / 3):
        raise ValueError("length")
    receipt = {
        "training_ready": False,
        "distribution_ready": False,
        "epochs": reports,
        "trial": file_hash(AUDIT / "trial.json"),
        "draws": sum(r["rows"] for r in reports),
        "epoch_ends": np.cumsum([r["updates"] for r in reports]).tolist(),
    }
    immutable(AUDIT / "checked.json", receipt)
    print(receipt)


if __name__ == "__main__":
    main()
