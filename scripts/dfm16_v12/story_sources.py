"""Rebuild the pre-review English and Danish story reserves from pinned training rows."""

import re
import unicodedata
from pathlib import Path

import pyarrow.parquet as pq

from dfm12.io import digest, file_hash, load, lock, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows

DATA = Path("data/dfm16")
ROOT = DATA / "quality-revision/v12/stories-01"
OLD = DATA / "english-production-fullscale-v1-20261030"
SOURCE = DATA / "expansion-v1/downloads/SimpleStories__SimpleStories"
TASKS = ("creative", "revision", "summary", "rewrite", "qa")
MODELS = ("gemma-4-31b", "gemma-4-26b-a4b")
HISTORICAL_MODELS = (*MODELS, "DFM-Mimir-v1.8")


def normalized(text):
    return digest(re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold()))


def stories(path):
    for batch in pq.ParquetFile(path).iter_batches(columns=["story"]):
        yield from batch.column(0).to_pylist()


def prepare():
    receipt = OLD / "source-candidate-receipt.json"
    old = load(receipt)
    pins = dict(old["input_pins"])
    queue = str(OLD / "source-candidates.jsonl")
    pins[queue] = old["outputs"][queue]
    extra = DATA / "english-production-v1-20261030/sources.jsonl"
    test = SOURCE / "snapshot/data/test-00000-of-00001.parquet"
    for path in (extra, receipt, test, SOURCE / "source.json"):
        pins[str(path)] = file_hash(path)
    excluded = set()
    train = []
    for name, expected in pins.items():
        path = Path(name)
        if file_hash(path) != expected:
            raise ValueError(f"pin mismatch {path}")
        if path.suffix == ".jsonl":
            for row in rows(path):
                family = row.get("family") or row.get("provenance", {}).get(
                    "source_family"
                )
                if not family:
                    raise ValueError(f"missing family {path}")
                excluded.add(family)
        elif path.name.startswith("train-"):
            train.append(path)
    if len(train) != 7:
        raise ValueError("incomplete train split")
    revision = load(SOURCE / "source.json")["revision"]
    blocked = {normalized(text) for text in stories(test) if text}
    pool = {}
    scanned = 0
    for path in sorted(train):
        for index, text in enumerate(stories(path)):
            scanned += 1
            if not text:
                continue
            family = digest(text)
            if family in excluded:
                blocked.add(normalized(text))
            elif 180 <= len(text) <= 900:
                key = normalized(text)
                pool.setdefault(
                    key,
                    {
                        "family": family,
                        "normalized": key,
                        "text": text,
                        "provenance": {
                            "repo_id": "SimpleStories/SimpleStories",
                            "revision": revision,
                            "file": str(path.relative_to(SOURCE / "snapshot")),
                            "row": index,
                        },
                    },
                )
    if scanned != old["scanned_train_rows"]:
        raise ValueError("row count")
    keys = sorted(pool.keys() - blocked, key=lambda k: digest(["v12-01", k]))
    outputs = {}
    for offset, lang in enumerate(("en", "da")):
        reserve = [dict(pool[k], language=lang) for k in keys[offset::2]]
        matched = [
            dict(
                source, task=TASKS[i % 5], generator=model, id=f"{lang}-{i:02}-{model}"
            )
            for i, source in enumerate(reserve[:20])
            for model in HISTORICAL_MODELS
        ]
        for kind, records in (("reserve", reserve), ("matched", matched)):
            path = ROOT / f"{lang}-{kind}.jsonl"
            immutable_rows(path, records)
            outputs[path.name] = {"rows": len(records), "sha256": file_hash(path)}
    immutable(
        ROOT / "intake.json",
        {
            "inputs": pins,
            "outputs": outputs,
            "scanned": scanned,
            "excluded_raw": len(excluded),
            "training_ready": False,
            "pending": [
                "benchmark scan",
                "source review",
                "Danish adaptation and fidelity review",
            ],
        },
    )


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    with lock(ROOT / ".lock"):
        prepare()
