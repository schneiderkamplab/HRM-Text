"""Draw blinded, checksum-verified samples from DFM16 release packages."""

import csv
import hashlib
import json
import random
from pathlib import Path

import pyarrow.parquet as pq

from scripts.dfm16_quality_exposure import OUT


def sample(root, quota):
    manifest = json.loads((root / "metadata/manifest.json").read_text())
    size = manifest["rows"]
    indices = sorted(
        random.Random("dfm17:" + root.name).sample(range(size), min(quota, size))
    )
    start = 0
    for part in manifest["files"]:
        stop = start + part["rows"]
        chosen = [i - start for i in indices if start <= i < stop]
        if chosen:
            path = root / part["file"]
            with path.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != part["sha256"]:
                    raise ValueError(path)
            table = pq.read_table(path)
            if table.num_rows != part["rows"]:
                raise ValueError(path)
            for i, row in zip(chosen, table.take(chosen).to_pylist(), strict=True):
                row.pop("audit_json", None)
                for k in ("messages", "tools", "provenance"):
                    row[k] = json.loads(row.pop(k + "_json") or "null")
                yield dict(
                    row,
                    package=root.name,
                    file=part["file"],
                    sha256=part["sha256"],
                    index=i,
                )
        start = stop
    if start != size:
        raise ValueError(root)


if __name__ == "__main__":
    dest = OUT / "packages"
    dest.mkdir(exist_ok=True, parents=True)
    with (OUT / "dfm16-0.csv").open() as f:
        names = {
            r["response_source"]
            for r in csv.DictReader(f)
            if r["stage"].startswith("sampled_dfm16")
        }
    packages = {name: [] for name in sorted(names)}
    roots = list(Path("exports_dfm16").glob("*/metadata/manifest.json"))
    roots.extend(Path("data/dfm16").glob("*/exports/*/metadata/manifest.json"))
    for manifest in sorted(roots):
        root = manifest.parent.parent
        name = root.name
        meta = json.loads(manifest.read_text())
        origin = json.loads((manifest.parent / "sources.json").read_text()).get(
            "origins", []
        )
        matches = names.intersection(
            (name, meta.get("hf_repo_id"))
        ) or names.intersection(x for x in origin if isinstance(x, str))
        if len(matches) != 1:
            print("ambiguous", name, flush=True)
            continue
        source = next(iter(matches))
        quota = 100 if "-fo-" in name or "faroese" in name else 50
        rows = list(sample(root, quota))
        with (dest / (name + ".jsonl")).open("w") as f:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=f)
        packages[source].append(
            {
                "package": name,
                "available": meta["rows"],
                "drawn": len(rows),
                "manifest": str(manifest),
            }
        )
        print(name, len(rows), flush=True)
    (OUT / "coverage.json").write_text(json.dumps(packages, indent=2))
