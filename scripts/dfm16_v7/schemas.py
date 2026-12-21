"""Independently check the parameter declarations for surviving Icelandic tool records."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError

from scripts.dfm16_v7.census import V, load
from scripts.dfm16_v7.source import S


def scan(i):
    path = Path(S[i]["path"].replace("/tokenized/", "/training/"))
    unique = {}
    with path.open("rb") as f:
        for u, line in enumerate(f):
            if u not in groups[i]:
                continue
            r = json.loads(line)
            for t in r["tools"]:
                schema = t["function"].get(
                    "parameters", {"type": "object", "properties": {}}
                )
                pin = hashlib.sha256(
                    json.dumps(schema, sort_keys=True).encode()
                ).hexdigest()
                if pin not in unique:
                    unique[pin] = schema
    return unique


def valid(item):
    pin, schema = item
    try:
        Draft7Validator.check_schema(schema)
    except SchemaError:
        return pin
    return None


if __name__ == "__main__":
    held = set(load(V, "holds")["k"])
    groups = {}
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if k not in held:
            groups.setdefault(i, set()).add(u)
    unique = {}
    with ProcessPoolExecutor(32) as pool:
        for result in pool.map(scan, groups, chunksize=4):
            unique.update(result)
        print(len(unique), flush=True)
        invalid = sorted(k for k in pool.map(valid, unique.items(), chunksize=100) if k)
    print(len(invalid), flush=True)
    (V / "schemas.json").write_text(
        json.dumps({"checked": len(unique), "invalid": invalid})
    )
