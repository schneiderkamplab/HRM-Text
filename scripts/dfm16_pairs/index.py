"""Reconstruct source-ordered targets with exact response offsets as stable identities."""

import csv
import json

import numpy as np

from scripts.dfm16_quality_candidate import BASE
from scripts.dfm16_quality_exposure import OUT, RANGES

ROOT = OUT / "pairs"
SOURCES = (
    "giannor_tv2r_instruction__giannor_",
    "dfm12-dala-",
    "dfm13_dala_",
    "dfm14_dala_",
    "dfm12-multilingual-synthetic-",
)
FIELDS = ("inst_start", "inst_len", "resp_start", "resp_len")
DTYPE = np.dtype(
    [("a", "<u8"), ("b", "<u4"), ("x", "<u8"), ("y", "<u4"), ("rid", "<u4")]
)


def index():
    ranges = json.loads(RANGES.read_text())["ranges"]
    ends = np.array([r["end"] for r in ranges], dtype="uint64")
    relevant = np.array([r["source"].startswith(SOURCES) for r in ranges] + [False])
    folder = BASE / "epoch_0"
    arrays = [np.load(folder / (k + ".npy"), "r") for k in FIELDS]
    parts = []
    for i in range(0, len(arrays[0]), 2000000):
        sl = slice(i, i + 2000000)
        ids = ends.searchsorted(arrays[2][sl], side="right")
        keep = relevant[ids]
        part = np.empty(int(keep.sum()), dtype=DTYPE)
        for k, arr in zip(("a", "b", "x", "y"), arrays, strict=True):
            part[k] = arr[sl][keep]
        part["rid"] = ids[keep]
        parts.append(part)
    records = np.concatenate(parts)
    del parts
    print(len(records), flush=True)
    records = records[np.argsort(records["x"], kind="stable")]
    with (OUT / "dfm16-0.csv").open() as f:
        expected = {
            r["response_source"]: r
            for r in csv.DictReader(f)
            if r["response_source"].startswith(SOURCES)
        }
    ROOT.mkdir(exist_ok=True, parents=True)
    table = []
    bounds = records["x"].searchsorted(ends)
    for rid in np.flatnonzero(relevant):
        r = ranges[rid]
        left, right = (bounds[rid - 1] if rid else 0), bounds[rid]
        rows = records[left:right]
        if not len(rows):
            continue
        name = r["source"]
        e = expected.pop(name)
        if (
            len(rows),
            int(rows["b"].sum() + rows["y"].sum()),
            int(rows["y"].sum()),
        ) != tuple(int(e[k]) for k in ("rows", "sampled_tokens", "response_tokens")):
            raise ValueError(name)
        table.append(
            {"name": name, "left": int(left), "right": int(right), "rid": int(rid)}
        )
    if expected:
        raise ValueError(list(expected)[:3])
    np.save(ROOT / "targets.npy", records)
    (ROOT / "shards.json").write_text(json.dumps(table, indent=2))
    print(len(table), flush=True)


if __name__ == "__main__":
    index()
