"""Audit incomplete deliverables in the exact combined trial, including earlier results."""

import json
import re
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q

ELLIPSIS = re.compile(r"\.\.\.|…")


def strings(value, path=()):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for j, child in enumerate(value):
            yield from strings(child, (*path, j))
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from strings(child, (*path, key))


def findings(messages):
    for i, m in enumerate(messages):
        if m["role"] != "tool":
            continue
        try:
            content = json.loads(m["content"])
        except (ValueError, TypeError):
            continue
        for path, value in strings(content):
            if not path or not value:
                continue
            field = str(path[-1]).lower()
            reason = None
            if ELLIPSIS.search(value):
                if "boundar" in field or "boundary coordinates" in value.lower():
                    reason = "boundary_placeholder"
                elif value.startswith("data:") and ";base64," in value:
                    reason = "truncated_data_uri"
                elif value.startswith(("https://", "http://")):
                    reason = "elliptical_url"
            elif field == "tile_url" and value.startswith(("https://", "http://")):
                # Tool chains can include several calls before the final prose.
                for reply in messages[i + 1 :]:
                    if reply["role"] == "user":
                        break
                    if (
                        reply["role"] == "assistant"
                        and reply.get("content")
                        and not reply.get("tool_calls")
                    ):
                        if value not in reply["content"]:
                            reason = "tile_not_returned"
                        break
            if reason:
                yield [i, reason, list(path), digest(value)]


def main():
    root = Q / "combined"
    folder = root / "math-screened-01"
    report = folder / "continuity.json"
    provenance = load(report)
    for name, h in provenance["sha256"].items():
        if file_hash(root / name) != h:
            raise ValueError("continuity input changed")
    ids = set(np.load(folder / "patch-493980/rows.npy", "r")[:, 0].tolist())
    if len(ids) != provenance["rows"]:
        raise ValueError("patch identity")
    results = []
    counts = Counter()
    for r in rows(root / "selected.jsonl"):
        if r[4] not in ids:
            continue
        ids.remove(r[4])
        issues = list(findings(r[8]))
        if issues:
            counts.update({f[1] for f in issues})
            results.append({"id": r[4], "source": r[:3], "issues": issues})
    if ids:
        raise ValueError("missing target")
    dest = folder / "incomplete-01.jsonl"
    immutable_rows(dest, results)
    immutable(
        dest.with_suffix(".json"),
        {
            "training_ready": False,
            "continuity": file_hash(report),
            "flags": file_hash(dest),
            "counts": counts,
            "targets": len(results),
        },
    )
    print(len(results), counts)


if __name__ == "__main__":
    main()
