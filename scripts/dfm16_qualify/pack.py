"""Count exact production allocations on CPU with complete epoch tails."""

import json
import sys

import numpy as np

from multipack_sampler import MultipackDistributedBatchSampler, allocate
from scripts.dfm16_qualify.build import OUT, Q, load

CAP = 16384
WORLD = 8
ACC = 2


def rank_check(lengths, start, stop):
    parts = []
    for rank in range(WORLD):
        sampler = MultipackDistributedBatchSampler(
            CAP, lengths, num_replicas=WORLD, rank=rank, include_partial=True
        )
        rows, info = next(sampler.iter_with_info(start))
        if info["global_row_end"] != stop or lengths[rows].sum() > CAP:
            raise ValueError((start, rank))
        parts.append(rows)
    if not np.array_equal(np.sort(np.concatenate(parts)), np.arange(start, stop)):
        raise ValueError("partition")


def count(lengths):
    if not len(lengths) or lengths.min() < 1 or lengths.max() > 4096:
        raise ValueError("length")
    heap = np.empty(WORLD + 1, dtype=lengths.dtype)
    cursor = 0
    tokens = 0
    micro = 0
    checkpoints = []
    while cursor < len(lengths):
        start = cursor
        full, n, _, used = allocate(heap, start, lengths, rank=0, c=CAP, n=WORLD)
        cursor += int(n)
        micro += 1
        tokens += int(used)
        if (
            n < 1
            or (not full and cursor != len(lengths))
            or heap[1:].max() > CAP
            or heap[1:].sum() != used
        ):
            raise ValueError(start)
        if micro == 1 or micro % 100000 == 0 or cursor == len(lengths):
            rank_check(lengths, start, cursor)
            print(micro, cursor, tokens, flush=True)
        if micro % ACC == 0 or cursor == len(lengths):
            checkpoints.append((cursor, tokens))
    if cursor != len(lengths) or tokens != int(lengths.sum()):
        raise ValueError("lost rows")
    return {
        "microbatches": micro,
        "updates": len(checkpoints),
        "rows": cursor,
        "autoregressive_tokens": tokens,
        "tail_microbatches": (micro - 1) % ACC + 1,
        "last_start": start,
    }, np.array(checkpoints, dtype=np.int64)


def main(epoch):
    src = OUT / f"epoch_{epoch}"
    lengths = load(src, "inst_len") + load(src, "resp_len") - 1
    receipt, checkpoints = count(lengths)
    receipt["epoch"] = epoch
    np.save(Q / f"updates-{epoch}.npy", checkpoints)
    (Q / f"packing-{epoch}.json").write_text(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main(int(sys.argv[1]))
