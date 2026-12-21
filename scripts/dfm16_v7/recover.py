"""Reconstruct typed terminal turns from source. Never bind ID-less observations."""

import json
import os
from multiprocessing import get_context

import jinja2
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, V
from scripts.dfm16_v7.protocol import Draft7Validator, encode, expected, normalize
from scripts.dfm16_v7.source import original, pq


def block(job):
    i, g, n = job
    out = []
    rows = pq.ParquetFile(original(i)).read_row_group(g)
    for j in sorted(candidates[i].intersection(range(n, n + len(rows)))):
        r = rows.slice(j - n, 1).to_pylist()[0]
        try:
            ms, tools = normalize(r)
            if len(ms) != 3 or [m["role"] for m in ms] != [
                "system",
                "user",
                "assistant",
            ]:
                continue
            for t in tools:
                Draft7Validator.check_schema(t["function"]["parameters"])
            x, y = encode(ms, tools, 2, tok, template)
            if tok.decode(y, skip_special_tokens=False) != expected(
                ms[-1]["tool_calls"]
            ):
                continue
            out.append((i, j, r["id"], x, y))
        except (ValueError, KeyError, TypeError, DraftError):
            continue
    return out


if __name__ == "__main__":
    from jsonschema.exceptions import SchemaError as DraftError

    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    candidates = {}
    jobs = []
    for i in [5532, 5533]:
        candidates[i] = {
            int(k)
            for k, v in json.loads((V / f"trace-{i}.json").read_text())[
                "reasons"
            ].items()
            if v == "legacy_serialization"
        }
        f = pq.ParquetFile(original(i))
        n = 0
        for g in range(f.num_row_groups):
            jobs.append((i, g, n))
            n += f.metadata.row_group(g).num_rows
    with get_context("fork").Pool(24) as pool:
        out = [r for group in pool.imap(block, jobs) for r in group]
    print(len(out))
    with (V / "recovered.jsonl").open("w") as f:
        for r in out:
            print(json.dumps(r), file=f)
