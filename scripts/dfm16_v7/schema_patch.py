"""Validate the two lossless Icelandic declaration fixes against frozen native spans."""

import hashlib
import json
from pathlib import Path

import jinja2
import numpy as np
from jsonschema import Draft7Validator
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.protocol import encode, normalize
from scripts.dfm16_v7.source import S


def repair(schema):
    for name, p in schema["properties"].items():
        if p.get("required") is True and name in schema.get("required", []):
            del p["required"]
        if isinstance(p.get("description"), list) and all(
            isinstance(s, str) for s in p["description"]
        ):
            p["description"] = str(p["description"])
    Draft7Validator.check_schema(schema)


def main():
    bad = {r[0]: r[1] for r in json.loads((V / "schema-detail.json").read_text())}
    if set(bad.values()) != set(
        json.loads((V / "schemas.json").read_text())["invalid"]
    ):
        raise ValueError("schema coverage")
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    patches = {}
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if k not in bad:
            continue
        if r:
            raise ValueError("expected unchanged identity")
        path = Path(S[i]["path"].replace("/tokenized/", "/training/"))
        row = json.loads(path.read_bytes().splitlines()[u])
        for tool in row["tools"]:
            schema = tool["function"]["parameters"]
            if (
                hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest()
                == bad[k]
            ):
                repair(schema)
                patches[k] = schema
        ms, tools = normalize(row)
        p, t = encode(ms, tools, j, tok, template)
        a, n, x, y = keys[k]
        if not np.array_equal(base[a : a + n], p) or not np.array_equal(
            base[x : x + y], t
        ):
            raise ValueError("render")
    if set(patches) != set(bad):
        raise ValueError("patch coverage")
    (V / "schema-patches.json").write_text(json.dumps(patches))
    print(len(patches))


if __name__ == "__main__":
    main()
