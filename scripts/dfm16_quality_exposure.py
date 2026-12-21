"""Run from repo root with python -m scripts.dfm16_quality_exposure."""

import csv
import json
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.manifest import RANGES

OUT = Path("data/dfm16/quality-revision")
DATA = Path("data")


def array(root, key):
    return np.load(root / "epoch_0" / (key + ".npy"), mmap_mode="r")


def boundaries(root):
    from multipack_sampler import MultipackDistributedBatchSampler

    lengths = array(root, "inst_len") + array(root, "resp_len") - 1
    sampler = MultipackDistributedBatchSampler(
        batch_max_length=16384,
        lengths=lengths,
        num_replicas=16,
        rank=0,
        drop_last_batch=False,
        include_partial=True,
    )
    ends = {}
    for step, (_, info) in enumerate(sampler.iter_with_info(), 1):
        if step % 50000 == 0:
            ends[step] = info["global_row_end"]
            print(step, ends[step], flush=True)
            if step == 200000:
                break
    if ends.get(50000) != 38101388 or len(ends) != 4:
        raise ValueError(ends)
    ends[531827] = len(lengths)
    return ends


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    root = DATA / "sampled_dfm15_prelude_decontaminated_16k"
    prior = DATA / "sampled_dfm15_prelude"
    base = Path(json.loads((root / "source-validation.json").read_text())["source"])
    ranges = json.loads(RANGES.read_text())["ranges"]
    limits = np.array([r["end"] for r in ranges])
    if [r["start"] for r in ranges] != [0, *limits[:-1]]:
        raise ValueError("Noncontiguous source ranges")
    ends = boundaries(root)
    (OUT / "cursors.json").write_text(json.dumps(ends))
    # Conversion writes each instance sequentially, including repeated draws.
    original = array(prior, "inst_start")
    array(base, "inst_start")
    responses = array(base, "resp_start")
    selected = array(root, "inst_start")
    inst, resp = (array(root, k) for k in ("inst_len", "resp_len"))
    counts = np.zeros((len(limits), 3), dtype=np.int64)
    lo = cursor = 0
    for step, end in ends.items():
        while cursor < end:
            stop = min(cursor + 1000000, end)
            sl = slice(cursor, stop)
            offsets = selected[sl]
            hi = min(len(original), lo + len(offsets) + 100000)
            while hi < len(original) and original[hi - 1] < offsets[-1]:
                hi = min(len(original), hi + 100000)
            idx = lo + np.searchsorted(original[lo:hi], offsets)
            if not np.array_equal(original[idx], offsets) or np.any(np.diff(idx) <= 0):
                raise ValueError("Invalid conversion join")
            for key, values in (("inst_len", inst), ("resp_len", resp)):
                if not np.array_equal(array(prior, key)[idx], values[sl]):
                    raise ValueError(key)
            ids = limits.searchsorted(responses[idx], side="right")
            for col, weight in enumerate((None, inst[sl] + resp[sl] - 1, resp[sl])):
                counts[:, col] += np.bincount(
                    ids, weights=weight, minlength=len(limits)
                ).astype(np.int64)
            lo, cursor = idx[-1] + 1, stop
        with (OUT / f"prelude-{step}.csv").open("w") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "range_id",
                    "stage",
                    "response_source",
                    "rows",
                    "input_tokens",
                    "response_tokens",
                ]
            )
            for i, row in enumerate(counts):
                if row[0]:
                    writer.writerow([i, ranges[i]["stage"], ranges[i]["source"], *row])
        print(step, counts.sum(axis=0), flush=True)


if __name__ == "__main__":
    main()
