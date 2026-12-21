"""Flag numeric call arguments missing from prior evidence. Never auto-reject conversions."""

import argparse
import json
import re
from collections import Counter
from decimal import DecimalException

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.numeric import NUMBER, value
from scripts.dfm16_v12.pool import Q


def leaves(arg):
    if isinstance(arg, dict):
        for v in arg.values():
            yield from leaves(v)
    elif isinstance(arg, list):
        for v in arg:
            yield from leaves(v)
    elif type(arg) in (str, int, float) and NUMBER.fullmatch(str(arg).strip()):
        yield str(arg).strip()


def flags(messages, tools, icelandic=False):
    schemas = {
        t["function"]["name"]: t["function"]["parameters"].get("properties", {})
        for t in tools
    }
    known = set()
    for i, m in enumerate(messages):
        if m["role"] in ("user", "tool"):
            text = m.get("content") or ""
            for start in re.finditer(r"\[[^\[\]]*\]", text):
                try:
                    parsed = json.loads(start.group())
                except ValueError:
                    continue
                for item in leaves(parsed):
                    try:
                        known.add(value(item))
                    except (ValueError, DecimalException):
                        pass
            for raw in NUMBER.findall(text):
                try:
                    known.add(value(raw, icelandic and m["role"] == "user"))
                except (ValueError, DecimalException):
                    pass
        for j, c in enumerate(m.get("tool_calls") or []):
            f = c["function"]
            props = schemas[f["name"]]
            for k, arg in f["arguments"].items():
                if props.get(k, {}).get("default") == arg:
                    continue
                for raw in leaves(arg):
                    try:
                        if value(raw) in known:
                            continue
                    except (ValueError, DecimalException):
                        continue
                    yield [i, j, f["name"], k, raw]


def main(stage):
    root = Q / stage
    retained = {k for k, dup in rows(root / "unique.jsonl") if not dup}
    path = root / "selected.jsonl"
    tally = Counter()
    held = []
    for r in rows(path):
        if r[4] not in retained:
            continue
        retained.remove(r[4])
        issues = list(flags(r[8], r[9], r[0] not in (5532, 5533)))
        if issues:
            held.append({"id": r[4], "flags": issues})
            tally.update((f[2], f[3]) for f in issues)
    if retained:
        raise ValueError("coverage")
    immutable_rows(root / "argument-review-v3.jsonl", held)
    immutable(
        root / "argument-review-v3.json",
        {
            "training_ready": False,
            "flagged": len(held),
            "selected_sha256": file_hash(path),
            "counts": [[*k, n] for k, n in tally.most_common()],
        },
    )
    print(len(held), tally.most_common(5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
