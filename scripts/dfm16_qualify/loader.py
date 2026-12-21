"""Exercise the production CPU loader with qualified lengths in an isolated staging directory."""

import json
import tempfile
from pathlib import Path

import numpy as np

from dataset_new import V1Dataset, V1DatasetConfig
from models.common import IGNORE_LABEL_ID
from scripts.dfm16_qualify.build import FIELDS, OUT, Q, load
from scripts.dfm16_qualify.pack import CAP, WORLD


def check(ds, rows, arrays, base, suffix):
    batch, _ = ds._load_batch(rows)

    def span(offset, length):
        i, n = int(offset), int(length)
        if i < len(base):
            return base[i : i + n]
        i -= len(base)
        return suffix[i : i + n]

    inp = np.zeros(CAP, np.int32)
    labels = np.full(CAP, IGNORE_LABEL_ID, np.int32)
    positions = np.zeros(CAP, np.int32)
    cursor = 0
    for i in rows:
        a, b, x, y = [v[i] for v in arrays]
        prompt = span(a, b)
        answer = span(x, y)
        stop = cursor + len(prompt) + len(answer) - 1
        inp[cursor:stop] = np.concatenate([prompt, answer])[:-1]
        labels[stop - len(answer) : stop] = answer
        positions[cursor:stop] = np.arange(stop - cursor)
        cursor = stop
    for key, value in [
        ("inputs", inp),
        ("labels", labels),
        ("position_ids", positions),
    ]:
        if not np.array_equal(batch[key].numpy(), value):
            raise ValueError(key)
    return len(rows)


def smoke(path, e, info):
    ds = V1Dataset(
        V1DatasetConfig(
            seed=161205,
            dataset_path=str(path),
            batch_max_length=CAP,
            drop_last_batch=False,
            target_only=True,
            preserve_epoch_tail=True,
            rank=0,
            num_replicas=WORLD,
        )
    )
    ds.set_epoch(e)
    ds._load_dataset_before_epoch_begin()
    arrays = [load(path / f"epoch_{e}", k) for k in FIELDS]
    base, suffix = load(path, "tokens.base"), load(path, "tokens.suffix")
    checked = 0
    for start in [0, len(arrays[0]) // 2, info["last_start"]]:
        rows, resume = next(ds._sampler.iter_with_info(start))
        if start == info["last_start"] and resume["global_row_end"] != len(arrays[0]):
            raise ValueError("tail")
        checked += check(ds, rows, arrays, base, suffix)
    edited = load(Q, f"edited-{e}")
    for i in range(0, len(edited), 4):
        checked += check(ds, edited[i : i + 4], arrays, base, suffix)
    return {"epoch": e, "checked": checked, "edited": len(edited)}


def main():
    reports = []
    verified = json.loads((Q / "verified.json").read_text())
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        path = Path(tmp)
        for f in OUT.iterdir():
            if f.name != "metadata.json":
                (path / f.name).symlink_to(f.resolve())
        meta = json.loads((OUT / "metadata.json").read_text())
        meta["training_ready"] = True
        (path / "metadata.json").write_text(json.dumps(meta))
        for e in range(3):
            info = json.loads((Q / f"packing-{e}.json").read_text())
            v = verified[e]
            if (
                info["rows"] != v["rows"]
                or info["autoregressive_tokens"] != v["tokens"] - v["rows"]
            ):
                raise ValueError("packing")
            reports.append(smoke(path, e, info))
            print(reports[-1], flush=True)
    (Q / "loader.json").write_text(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
