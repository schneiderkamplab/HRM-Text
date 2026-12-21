"""Non-training DFM16 draft. Emit reversible exclusions in final DFM16 coordinates."""

import json
from hashlib import sha256

import numpy as np

from scripts.dfm16_quality_exposure import DATA, OUT, RANGES

BASE = DATA / "sampled_dfm16_silo_finnish_v1_20261208"
PREFIX = "dfm12-multilingual-synthetic-fo__"


def intersects(offset, length, intervals):
    starts, ends = intervals
    idx = np.searchsorted(ends, offset, side="right")
    return (
        (length > 0)
        & (idx < len(ends))
        & (starts[np.minimum(idx, len(ends) - 1)] < offset + length)
    )


def draft(epoch):
    src = DATA / "sampled_dfm15_decontaminated"
    exclusions = np.load(src / "removal-intervals.npy").T.copy()
    ranges = [
        r
        for r in json.loads(RANGES.read_text())["ranges"]
        if r["source"].startswith(PREFIX)
    ]
    if len(ranges) != 6:
        raise ValueError(ranges)
    quarantine = np.array(
        [(r["start"], r["end"]) for r in ranges], dtype=np.uint64
    ).T.copy()
    folder = BASE / f"epoch_{epoch}"
    keys = ("inst_start", "inst_len", "resp_start", "resp_len")
    arrays = [np.load(folder / (k + ".npy"), mmap_mode="r") for k in keys]
    totals = np.zeros((4, 3), dtype=np.int64)
    removed = []
    digest = sha256()
    for i in range(0, len(arrays[0]), 1000000):
        a, b, x, y = [v[i : i + 1000000] for v in arrays]
        for v in (a, b, x, y):
            digest.update(v)
        reason = np.zeros(len(a), dtype=np.uint8)
        for start, length in ((a, b), (x, y)):
            reason |= intersects(start, length, exclusions)
            reason |= intersects(start, length, quarantine).astype(np.uint8) * 2
        for j, weight in enumerate((None, b + y, y)):
            totals[:, j] += np.bincount(reason, weights=weight, minlength=4).astype(
                np.int64
            )
        removed.append(
            np.column_stack((i + np.flatnonzero(reason), reason[reason != 0])).astype(
                np.uint32
            )
        )
    expected = json.loads((BASE / "ready.json").read_text())["epochs"][epoch]
    receipt = json.loads((src / "validated.json").read_text())["epochs"][epoch]
    if (
        totals[:, 0].sum() != expected["rows"]
        or totals[:, 1].sum() != expected["tokens"]
    ):
        raise ValueError("DFM16 totals")
    if (
        totals[1::2, 0].sum() != receipt["removed_rows"]
        or totals[1::2, 1].sum() != receipt["removed_tokens"]
    ):
        raise ValueError("Inherited removal mismatch")
    output = OUT / f"draft-{epoch}.npy"
    np.save(output, np.concatenate(removed))
    info = {
        "training_ready": False,
        "base": str(BASE),
        "epoch": epoch,
        "index_sha256_interleaved_1M": digest.hexdigest(),
        "fields": keys,
        "exclusions_sha256": sha256(output.read_bytes()).hexdigest(),
        "columns": ["zero_based_row", "reason_bits"],
        "reasons": {"1": "inherited removal", "2": PREFIX},
        "quarantine": ranges,
        "totals_by_reason": totals.tolist(),
        "measures": ["rows", "sampled_tokens", "response_tokens"],
    }
    output.with_suffix(".json").write_text(json.dumps(info, indent=2))
    print(epoch, totals.tolist(), flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for epoch in range(3):
        draft(epoch)
