"""Locate flagged conversations and compare the native replay with v6."""

import gzip
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.protocol import normalize
from scripts.dfm16_v7.source import Path, S, original, read, selected
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example


def rows(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as f:
            yield from map(json.loads, f)
    else:
        yield from read(path)


def trace(i):
    path = original(i)
    if not path:
        return i, "missing"
    source = Path(S[i]["path"])
    flags = {u: k for ii, u, k in errors if ii == i}
    meta = json.loads((source / "metadata.json").read_text())
    where = []
    records = {}
    reasons = {}
    for n, r in enumerate(rows(path)):
        if i in (5532, 5533):
            ms = r["messages"]
            if any(
                m.get("function_calls") or m.get("role") == "environment" for m in ms
            ):
                try:
                    normalize(r, strict_order=False)
                except (
                    ValueError,
                    TypeError,
                    SyntaxError,
                    KeyError,
                    AttributeError,
                    OverflowError,
                ) as exc:
                    reasons[n] = (
                        str(exc)[:40] if type(exc) == ValueError else type(exc).__name__
                    )
                else:
                    reasons[n] = "legacy_serialization"
            continue
        for j in selected(r):
            u = len(where)
            where.append((n, j))
            if u in flags:
                ex = next(examples_from_messages(r["messages"], r.get("tools"), j))
                pair = tokenize_example(
                    tok,
                    template,
                    ex,
                    False,
                    meta.get("max_seq_len"),
                    meta.get("preserve_first_user", False),
                )
                a, b, x, y = keys[flags[u]]
                match = bool(
                    pair
                    and np.array_equal(pair[0], tokens[a : a + b])
                    and np.array_equal(pair[1], tokens[x : x + y])
                )
                records[u] = [n, j, match]
    if where:
        np.save(V / f"raw-{i}.npy", np.array(where, np.int32))
    (V / f"trace-{i}.json").write_text(
        json.dumps(
            {
                "path": str(path),
                "sha256": hashlib.file_digest(path.open("rb"), "sha256").hexdigest(),
                "records": records,
                "reasons": reasons,
            }
        )
    )
    return (
        i,
        len(where),
        len(load(source, "inst_len")),
        len(records),
        sum(r[2] for r in records.values()),
        len(reasons),
    )


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    keys = load(LOG / "eligibility", "keys")
    tokens = load(BASE, "tokens.base")
    errors = list(map(json.loads, (V / "flags.jsonl").open()))
    ids = {i for i, u, k in errors if not (V / f"turns-{i}.npy").exists()} | {9515}
    with ProcessPoolExecutor(32) as pool:
        for f in [pool.submit(trace, i) for i in sorted(ids, reverse=True)]:
            print(f.result(), flush=True)
