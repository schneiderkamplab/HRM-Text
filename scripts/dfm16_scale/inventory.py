"""Reconcile sampled source rows for all epochs and bind physical ownership ranges."""

import csv
import itertools
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_scale.backing import BASE, OUT, T, array
from scripts.dfm16_story_calibration import immutable, immutable_rows

LOG = Path("logs/repairs/qwen35-dfm16")
FIELDS = ("inst_start", "inst_len", "resp_start", "resp_len")


def sources():
    data = [
        json.loads(l)
        for f in ("source-check", "additions")
        for l in (LOG / (f + ".jsonl")).open()
    ]
    if data[0]["start"] or any(
        a["end"] != b["start"] for a, b in itertools.pairwise(data)
    ):
        raise ValueError("range gap")
    ends = Coordinates(T / "removal-intervals.npy").project([r["end"] for r in data])
    if ends[-1] != len(array(T, "tokens.base")):
        raise ValueError(("end", ends[-1]))
    return data, ends


def arrays(e):
    return [array(T / f"epoch_{e}", f) for f in FIELDS]


def main():
    OUT.mkdir(exist_ok=True)
    data, ends = sources()
    mapping = defaultdict(list)
    for i, r in enumerate(data):
        mapping[r["stage"], r["source"]].append(i)
    tables = {}
    stats = {}
    for e in range(3):
        folder = T / f"epoch_{e}"
        inventory = list(csv.DictReader((folder / "inventory.csv").open()))
        info = load(folder / "review.json")
        totals = Counter()
        for r in inventory:
            k = (r["stage"], r["response_source"])
            if k not in mapping and k[0] not in (
                "v13-editorial",
                "bilingual-screen-15",
            ):
                raise ValueError(k)
            item = tables.setdefault(
                k, {"stage": k[0], "source": k[1], "ranges": mapping[k], "epochs": []}
            )
            if len(item["epochs"]) != e:
                raise ValueError(k)
            values = {
                j: int(r[j]) for j in ("rows", "sampled_tokens", "response_tokens")
            }
            item["epochs"].append(values)
            totals.update(values)
        if [totals[k] for k in ("rows", "sampled_tokens", "response_tokens")] != [
            info[k] for k in ("rows", "tokens", "response_tokens")
        ]:
            raise ValueError("totals")
        stats[str(e)] = totals
    if any(len(r["epochs"]) != 3 for r in tables.values()):
        raise ValueError("coverage")
    immutable_rows(OUT / "inventory.jsonl", tables.values())
    immutable_rows(
        OUT / "source-ranges.jsonl",
        [{**r, "mapped_end": int(end)} for r, end in zip(data, ends, strict=True)],
    )
    inputs = (
        [T / f"epoch_{e}/inventory.csv" for e in range(3)]
        + [LOG / (k + ".jsonl") for k in ("source-check", "additions")]
        + [
            OUT / "inventory.jsonl",
            OUT / "source-ranges.jsonl",
            BASE / "v13/trial-02/checked.json",
        ]
    )
    report = {
        "entries": len(tables),
        "active": sum(any(e["rows"] for e in r["epochs"]) for r in tables.values()),
        "totals": stats,
        "pins": {str(p): file_hash(p) for p in inputs},
    }
    immutable(OUT / "inventory.json", report)
    print(report["entries"], report["active"], stats)
    # First live response per physical input shard, including low-frequency sources.
    x = arrays(0)[2]
    first = np.full(len(data) + 1, len(x), dtype=np.int64)

    def sample(i):
        z = x[i : i + 2000000]
        owners = ends.searchsorted(z, side="right")
        a = np.full_like(first, len(x))
        np.minimum.at(a, owners, np.arange(i, i + len(z)))
        return a

    with ThreadPoolExecutor(12) as pool:
        for a in pool.map(sample, range(0, len(x), 2000000)):
            np.minimum(first, a, out=first)
    fields = arrays(0)
    examples = [
        {"range": i, "row": int(v), "coord": [int(a[v]) for a in fields]}
        for i, v in enumerate(first)
        if v < len(x)
    ]
    immutable_rows(OUT / "sentinels.jsonl", examples)
    print(len(examples))


if __name__ == "__main__":
    main()
