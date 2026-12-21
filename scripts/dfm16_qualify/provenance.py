"""Verify every canonical synthetic export against its pinned audit record."""

import gzip
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from scripts.dfm16_qualify.resolve import Q
from scripts.dfm16_v5.audit import SYN


def check(path):
    card = json.loads(path.read_text())
    stats = Counter()
    lang, task, _ = path.name.split(".")
    with gzip.open(card["train"]) as data, gzip.open(card["metadata"]) as meta:
        for line, record in zip(data, meta, strict=True):
            r = json.loads(line)
            m = json.loads(record)
            sha = hashlib.sha256(
                json.dumps(
                    r, sort_keys=True, ensure_ascii=False, separators=(",", ":")
                ).encode()
            ).hexdigest()
            if (
                sha != m["training_row_sha256"]
                or r["id"] != m["id"]
                or (r["language"], r["family"]) != (lang, task)
            ):
                raise ValueError((path, r["id"]))
            stats["verified"] += 1
            stats["origin_" + m["origin"]] += 1
            stats["effective_keep_" + str(m["outcome"].get("effective_keep"))] += 1
            stats["certified_" + str(m["outcome"].get("native_quality_certified"))] += 1
    return stats


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as pool:
        stats = sum(pool.map(check, sorted(SYN.glob("*.json"))), Counter())
    if stats["verified"] != 875000:
        raise ValueError(stats)
    print(stats)
    (Q / "provenance.json").write_text(json.dumps(stats, indent=2))
