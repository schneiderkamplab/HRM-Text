"""Verify every request of one completed model in the append-only mixed journal."""

import argparse
import hashlib
import json
from collections import Counter

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.quality_streams import EXPECTED, JOURNAL, Q, judge, requests


def collect(lines, model):
    entries = {}
    h = hashlib.sha256()
    for line in lines:
        if not line.endswith(b"\n"):
            break
        source, m, kind, pin, vote = json.loads(line)
        if m != model:
            continue
        key = tuple(source)
        if (
            key in entries
            or kind != "quality"
            or vote not in ("accept", "reject", "transport_error", "invalid")
        ):
            raise ValueError("review ledger")
        h.update(line)
        entries[key] = (pin, vote)
    return entries, h.hexdigest()


def main(model):
    with JOURNAL.open("rb") as f:
        entries, pin = collect(f, model)
    if len(entries) != EXPECTED:
        raise ValueError("incomplete model")
    source = Q / "bindings.jsonl"
    counts = Counter()
    groups = Counter()
    for r in rows(source):
        key, _ = next(
            (k, q) for k, q in requests([(r[:3], r[8], r[9])]) if k[1] == model
        )
        request, vote = entries.pop(tuple(key[0]))
        if request != key[3]:
            raise ValueError("request hash")
        counts[r[3] + "/" + vote] += 1
        groups[r[3]] += 1
    if entries or groups != load(Q / "bindings.json"):
        raise ValueError("binding coverage")
    immutable(
        Q / f"verified-{model}.json",
        {
            "training_ready": False,
            "model": model,
            "counts": counts,
            "journal_model_sha256": pin,
            "bindings_sha256": file_hash(source),
        },
    )
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=judge.MODELS)
    main(parser.parse_args().model)
