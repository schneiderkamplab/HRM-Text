"""Stage the production CPU loader and check every suffix draw and restored prefix."""

import json
import tempfile
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from scripts.dfm16_qualify import loader
from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_v7.build import lookup, make
from scripts.dfm16_v7.census import LOG, load
from scripts.dfm16_v8.recover import OUT, Q


def block(start):
    rows = selected[start : start + 2000]
    return sum(
        loader.check(ds, rows[s : s + 4], arrays, base, suffix)
        for s in range(0, len(rows), 4)
    )


def check(path, e):
    global ds, selected, arrays, base, suffix
    ds = loader.V1Dataset(
        loader.V1DatasetConfig(
            seed=161205,
            dataset_path=str(path),
            batch_max_length=loader.CAP,
            drop_last_batch=False,
            target_only=True,
            preserve_epoch_tail=True,
            rank=0,
            num_replicas=loader.WORLD,
        )
    )
    ds.set_epoch(e)
    ds._load_dataset_before_epoch_begin()
    arrays = [load(path / f"epoch_{e}", k) for k in FIELDS]
    base, suffix = load(path, "tokens.base"), load(path, "tokens.suffix")
    records = load(Q, "recovered")
    ids = records[records[:, 6] < 0, 0]
    keys = load(LOG / "eligibility", "keys")[ids]
    table = make(keys)
    seen = np.zeros(len(ids), np.int64)
    unchanged = []
    for start in range(0, len(arrays[0]), 2000000):
        ix, k = lookup(
            table, keys, *[v[start : start + 2000000].astype("i8") for v in arrays]
        )
        np.add.at(seen, k, 1)
        unchanged.append(start + ix)
    if not np.array_equal(seen, load(LOG / "eligibility", "counts")[ids, e]):
        raise ValueError("unchanged")
    edited = load(Q, f"edited-{e}")
    selected = np.sort(np.concatenate([edited, *unchanged]))
    if (np.diff(selected) <= 0).any():
        raise ValueError("coverage")
    with get_context("fork").Pool(32) as pool:
        checked = sum(pool.imap(block, range(0, len(selected), 2000)))
    if checked != len(selected):
        raise ValueError("loader")
    result = {
        "epoch": e,
        "checked": checked,
        "suffix_draws": len(edited),
        "unchanged_recovered": int(seen.sum()),
    }
    print(result, flush=True)
    return result


def main():
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        path = Path(tmp)
        for f in OUT.iterdir():
            if f.name != "metadata.json":
                (path / f.name).symlink_to(f.resolve())
        meta = json.loads((OUT / "metadata.json").read_text())
        meta["training_ready"] = True
        (path / "metadata.json").write_text(json.dumps(meta))
        results = [check(path, e) for e in range(3)]
        for e, result in enumerate(results):
            deadline = time.monotonic() + 900
            while not (Q / f"packing-{e}.json").exists():
                if time.monotonic() > deadline:
                    raise TimeoutError("packing")
                time.sleep(2)
            info = json.loads((Q / f"packing-{e}.json").read_text())
            n = info["rows"]
            current = loader.V1Dataset(
                loader.V1DatasetConfig(
                    seed=161205,
                    dataset_path=str(path),
                    batch_max_length=loader.CAP,
                    drop_last_batch=False,
                    target_only=True,
                    preserve_epoch_tail=True,
                    rank=0,
                    num_replicas=loader.WORLD,
                )
            )
            current.set_epoch(e)
            current._load_dataset_before_epoch_begin()
            fields = [load(path / f"epoch_{e}", k) for k in FIELDS]
            result["packed_rows"] = 0
            for start in (0, n // 2, info["last_start"]):
                rows, resume = next(current._sampler.iter_with_info(start))
                if start == info["last_start"] and resume["global_row_end"] != n:
                    raise ValueError("tail")
                result["packed_rows"] += loader.check(
                    current, rows, fields, base, suffix
                )
    (Q / "loader.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
