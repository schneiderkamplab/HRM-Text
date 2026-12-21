"""Identify the precise failing schema constraints and exposure."""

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
    out = []
    with path.open("rb") as f:
        for u, line in enumerate(f):
            if u not in groups[i]:
                continue
            r = json.loads(line)
            for t in r["tools"]:
                schema = t["function"].get("parameters", {})
                pin = hashlib.sha256(
                    json.dumps(schema, sort_keys=True).encode()
                ).hexdigest()
                if pin not in bad:
                    continue
                try:
                    Draft7Validator.check_schema(schema)
                except SchemaError as e:
                    out.append(
                        [
                            groups[i][u],
                            pin,
                            t["function"]["name"],
                            list(e.path),
                            e.message[:120],
                            schema.get("required"),
                        ]
                    )
    return out


if __name__ == "__main__":
    bad = set(json.loads((V / "schemas.json").read_text())["invalid"])
    held = set(load(V, "holds")["k"])
    groups = {}
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if k not in held:
            groups.setdefault(i, {})[u] = k
    with ProcessPoolExecutor(32) as pool:
        out = [r for group in pool.map(scan, groups, chunksize=4) for r in group]
    print(len(out), list({r[1]: r[2:] for r in out}.values())[:2])
    (V / "schema-detail.json").write_text(json.dumps(out))
