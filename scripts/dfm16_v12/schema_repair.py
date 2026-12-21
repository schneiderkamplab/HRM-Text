"""Conservative schema-only proposals, quarantined pending independent review."""

import copy
import json
import re
from collections import Counter

from jsonschema import Draft7Validator

from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v7.protocol import typed
from scripts.dfm16_v12 import numeric, replay
from scripts.dfm16_v12.unique import Q, rows

DEST = Q / "schema-01"


def canonical(name):
    return re.sub("[-_]", "", name).casefold()


def fix(args, schema):
    props = schema.get("properties", {})
    out = {}
    for key, value in args.items():
        names = [name for name in props if canonical(name) == canonical(key)]
        if key not in props and len(names) != 1:
            raise ValueError("ambiguous argument")
        name = key if key in props else names[0]
        if name in out:
            raise ValueError("collision")
        kind = props[name].get("type")
        if isinstance(value, str):
            if kind in ("integer", "number") and re.fullmatch(
                r"-?(0|[1-9][0-9]{0,14})", value
            ):
                value = int(value)
            elif kind == "boolean" and value in ("true", "false"):
                value = value == "true"
        elif kind == "string" and type(value) is int:
            value = str(value)
        out[name] = value
    if not Draft7Validator(schema).is_valid(out):
        raise ValueError("unresolved")
    return out


def repaired_link(raw, tools, legacy):
    messages, bundles = replay.screen.link(raw, tools, legacy)
    ms = copy.deepcopy(messages)
    schemas = {t["function"]["name"]: t["function"]["parameters"] for t in tools}
    for m in ms:
        for c in m.get("tool_calls") or []:
            fn = c["function"]
            args = typed(fn["arguments"])
            schema = schemas[fn["name"]]
            if (
                not Draft7Validator(schema).is_valid(args)
                or set(args) - schema.get("properties", {}).keys()
            ):
                fn["arguments"] = fix(args, schema)
    return ms, bundles


def main():
    DEST.mkdir(exist_ok=True)
    replay.init()
    keys = {
        tuple(r[:3])
        for r in rows(Q / "binding-status.jsonl")
        if r[3] == "schema_mismatch"
    }
    if len(keys) != 12177:
        raise ValueError("pool")
    tally = Counter()
    proposals = []
    ledger = []
    original = replay.prep.link
    try:
        replay.prep.link = repaired_link
        for line in replay.lines():
            key = tuple(json.loads(line.split("]", 1)[0][1:] + "]")[:3])
            if key not in keys:
                continue
            keys.remove(key)
            r = replay.prep.process(line)
            status = r[3]
            if status == "ok":
                status, _ = numeric.check(r)
                if status == "supported":
                    proposals.append(r)
            tally[status] += 1
            ledger.append([*key, status])
    finally:
        replay.prep.link = original
    if keys:
        raise ValueError("incomplete")
    immutable_rows(DEST / "ledger.jsonl", ledger)
    immutable_rows(DEST / "candidates.jsonl", proposals)
    immutable(DEST / "status.json", {"counts": tally, "training_ready": False})


if __name__ == "__main__":
    main()
