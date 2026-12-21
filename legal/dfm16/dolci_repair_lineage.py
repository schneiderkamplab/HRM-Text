"""Replay the Dolci conversion and join accepted rows to original source labels."""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.repair_dolci_tool_use import repaired_dolci_row


def verify(entry):
    source = ROOT / entry["source"]
    output = ROOT / entry["output"]
    labels = defaultdict(Counter)
    digest = hashlib.sha256()
    with output.open("rb") as retained:
        for batch in pq.ParquetFile(source).iter_batches(batch_size=128):
            for row in batch.to_pylist():
                counts = labels[row["dataset_source"]]
                counts["input_rows"] += 1
                expected, _ = repaired_dolci_row(row)
                if expected is None:
                    continue
                line = retained.readline()
                actual = json.loads(line)
                if actual["source_id"] != expected["source_id"]:
                    raise ValueError(f"Repair mismatch in {output} at {row['id']}")
                for field, value in expected.items():
                    if json.dumps(actual[field], sort_keys=True) != json.dumps(value, sort_keys=True):
                        counts["mismatch_" + field] += 1
                digest.update(line)
                counts["accepted_rows"] += 1
                counts["tool_responses"] += sum(m["role"] == "tool" for m in expected["messages"])
        if retained.read(1):
            raise ValueError(f"Extra retained rows in {output}")
    return dict(source=entry["source"], output=entry["output"], output_sha256=digest.hexdigest(),
                labels=labels)


if __name__ == "__main__":
    summary = ROOT / "data/converted_sources/dolci_tool_use_repaired/repair_summary.json"
    with ProcessPoolExecutor(max_workers=7) as workers:
        print(json.dumps(list(workers.map(verify, json.loads(summary.read_text())["files"])),
                         indent=2, sort_keys=True))
