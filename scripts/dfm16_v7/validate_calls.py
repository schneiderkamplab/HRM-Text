"""Check source IDs and independent wire text on flagged structured turns."""

import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor

from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.protocol import expected, normalize
from scripts.dfm16_v7.source import S, original
from scripts.dfm16_v7.trace import rows


def check(i):
    path = original(i)
    turns = load(V, f"turns-{i}")
    targets = {}
    for ii, u, k in flags:
        if i == ii:
            targets.setdefault(int(turns[u]["row"]), []).append(
                (int(turns[u]["turn"]), k)
            )
    bad = []
    for n, r in enumerate(rows(path)):
        if n not in targets:
            continue
        try:
            ms, tools = normalize(r)
            for tool in tools:
                Draft7Validator.check_schema(tool["function"]["parameters"])
            for j, k in targets.pop(n):
                a, b, x, y = keys[k]
                prompt = tok.decode(base[a : a + b].tolist(), skip_special_tokens=False)
                target = tok.decode(base[x : x + y].tolist(), skip_special_tokens=False)
                calls = ms[j].get("tool_calls")
                if calls and not target.endswith(expected(calls)):
                    raise ValueError("wire")
                prior = [
                    expected(m["tool_calls"]).removesuffix("<|tool_response>")
                    for m in ms[:j]
                    if m.get("tool_calls")
                ]
                for part in prior:
                    _, sep, prompt = prompt.partition(part)
                    if not sep:
                        raise ValueError("history")
        except (
            SchemaError,
            ValueError,
            TypeError,
            SyntaxError,
            KeyError,
            AttributeError,
            OverflowError,
        ):
            targets.pop(n, None)
            bad.append(n)
    if targets:
        raise ValueError(i)
    with path.open("rb") as f:
        h = hashlib.file_digest(f, "sha256").hexdigest()
    return i, {"path": str(path), "sha256": h, "bad": bad}


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    flags = list(map(json.loads, (V / "flags.jsonl").open()))
    with ProcessPoolExecutor(32) as pool:
        result = dict(
            pool.map(
                check,
                sorted(
                    {
                        i
                        for i, u, k in flags
                        if S[i]["source"].startswith(
                            ("dfm11-", "dolci_tool_use_repaired")
                        )
                    }
                ),
            )
        )
    (V / "wire.json").write_text(json.dumps(result))
    print(sum(len(v["bad"]) for v in result.values()))
