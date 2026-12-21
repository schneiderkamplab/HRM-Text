"""Decode actual sampled targets with full input history for parent and prefix."""

import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_quality_exposure import DATA, OUT, RANGES, array

PREFIX = DATA / "sampled_dfm16"


def selected_prefix():
    rng = np.random.default_rng(16000)
    positions = array(PREFIX, "addition_positions")
    n = len(array(PREFIX, "inst_len"))
    if not np.array_equal(
        positions, np.sort(rng.choice(n, len(positions), replace=False))
    ):
        raise ValueError("Unexpected prefix sampler")
    ids = positions[np.argsort(rng.permutation(len(positions)))]
    start = 0
    for item in json.loads((PREFIX / "additions.json").read_text()):
        stop = start + item["sampled_rows"]
        for i in rng.choice(ids[start:stop], min(stop - start, 50), replace=False):
            yield item["repo_id"], int(i)
        start = stop
    if start != len(ids):
        raise ValueError("Missing prefix rows")


def parent_targets(root):
    ranges = json.loads(RANGES.read_text())["ranges"]
    limits = np.array([r["end"] for r in ranges])
    labels = {}
    for i, r in enumerate(ranges):
        source = r["source"].split("__")[0]
        if re.match(
            r"dfm12-(multilingual-synthetic-|dyna-instruct-(fo|is)|dala-)|dfm13_((baltic|wave4)_synthetic_|dala_v2_)",
            source,
        ):
            labels[i] = source
    offsets = array(root, "resp_start")
    wanted = np.zeros(len(ranges), dtype=bool)
    wanted[list(labels)] = True
    rng = np.random.default_rng(161215)
    # Keep the smallest independent random keys per source across chunks.
    reservoir = defaultdict(list)
    for start in range(0, len(offsets), 2000000):
        ids = limits.searchsorted(offsets[start : start + 2000000], side="right")
        keep = np.flatnonzero(wanted[ids])
        order = keep[np.argsort(ids[keep])]
        cuts = np.flatnonzero(np.diff(ids[order])) + 1
        for group in np.split(order, cuts):
            if not len(group):
                continue
            label = labels[ids[group[0]]]
            quota = 100 if re.search(r"[-_]fo($|[-_])", label) else 50
            keys = rng.random(len(group))
            top = np.argsort(keys)[:quota]
            reservoir[label] = sorted(
                reservoir[label] + list(zip(keys[top], start + group[top]))
            )[:quota]
    for label, items in sorted(reservoir.items()):
        for _, i in items:
            yield label, int(i)


def decode(root, selected, filename):
    tokenizer = Tokenizer.from_file(
        json.loads((PREFIX / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    tokens = np.load(root / "tokens.npy", "r")
    arrays = [
        array(root, k) for k in ("inst_start", "inst_len", "resp_start", "resp_len")
    ]

    def row(item):
        source, i = item
        a, b, x, y = (int(v[i]) for v in arrays)
        return {
            "source": source,
            "epoch": 0,
            "row": i,
            "inst_start": a,
            "resp_start": x,
            "response_tokens": y,
            "history": tokenizer.decode(
                tokens[a : a + b].tolist(), skip_special_tokens=False
            ),
            "target": tokenizer.decode(
                tokens[x : x + y].tolist(), skip_special_tokens=False
            ),
        }

    with (OUT / filename).open("w") as f, ThreadPoolExecutor(8) as pool:
        for record in pool.map(row, selected):
            print(json.dumps(record, ensure_ascii=False), file=f)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    decode(PREFIX, selected_prefix(), "prefix-targets.jsonl")
    parent = Path(json.loads((PREFIX / "ready.json").read_text())["base"])
    decode(parent, parent_targets(parent), "parent-targets.jsonl")
