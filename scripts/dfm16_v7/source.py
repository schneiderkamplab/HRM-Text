"""Locate immutable structured inputs and identify exact assistant turn ordering."""

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from scripts.dfm16_v7.census import LOG, V, load
from scripts.tokenize_chat_template import normalize_tool_calls

S = [
    json.loads(line)
    for name in ("source-check", "additions")
    for line in (LOG / (name + ".jsonl")).open()
]


def original(i):
    name = S[i]["source"].replace("__", "/")
    src = Path(S[i]["path"])
    meta = json.loads((src / "metadata.json").read_text())
    for root in [
        "dfm8_chat_sources/export-upload-dfm8-synthetic",
        "dfm7_special_sources",
        "dfm8_special_sources",
        "dfm8_chat_sources/dfm8_special_sources",
        "downloads/datasets",
        "dfm7_chat_sources",
        "dfm10_dolci_tool_use_repaired_sources",
        "converted_dfm11_hub",
        "converted_sources",
        "dfm8_chat_sources",
        "dfm11_chat_sources",
    ]:
        path = Path("data") / root / name
        if path.is_file() and path.stat().st_size == meta.get("source_size"):
            return path


def read(path):
    if path.suffix == ".parquet":
        for b in pq.ParquetFile(path).iter_batches(batch_size=512):
            yield from b.to_pylist()
    else:
        with path.open() as f:
            yield from map(json.loads, f)


def selected(r):
    for j, m in enumerate(r.get("messages") or []):
        if r.get("target_message_index") not in (None, j):
            continue
        if m.get("role") == "assistant" and (
            (m.get("content") or "").strip()
            or normalize_tool_calls(m.get("tool_calls") or m.get("function_calls"))
        ):
            yield j


def locate(i):
    path = original(i)
    if not path:
        return i, "missing"
    pairs = [(n, j) for n, r in enumerate(read(path)) for j in selected(r)]
    size = len(load(Path(S[i]["path"]), "inst_len"))
    if len(pairs) == size:
        np.save(V / f"map-{i}.npy", np.array(pairs, np.int32))
    return i, len(pairs), size


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor, as_completed

    with ProcessPoolExecutor(12) as pool:
        for fut in as_completed(
            [
                pool.submit(locate, i)
                for i in [5532, 5533, 5257, 5258, 5259, *range(5544, 5550)]
            ]
        ):
            print(fut.result(), flush=True)
