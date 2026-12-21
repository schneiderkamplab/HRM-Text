"""Reproduce original spans before splitting a single two-result observation."""

import hashlib
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v8.recover import (
    BASE,
    ERRORS,
    encode,
    examples_from_messages,
    expected,
    normalize,
    tokenize_example,
    validate,
)
from scripts.dfm16_v10.icelandic import inspect
from scripts.dfm16_v10.triage import LOG, Q, S, V, load, rows


def split(r, j, pair):
    if inspect(r, j) != ("candidate", pair):
        raise ValueError("evidence")
    ms = [dict(m) for m in r["messages"]]
    for m in ms:
        if m["role"] == "tool" and m.get("tool_call_id") and m.get("name") == "tool":
            del m["name"]
    calls = ms[j - 2]["tool_calls"]
    ms[j - 1 : j] = [
        {"role": "tool", "tool_call_id": c["id"], "content": text}
        for c, text in zip(calls, ms[j - 1]["content"].splitlines(), strict=True)
    ]
    return normalize({"messages": ms, "tools": r["tools"]}, strict_order=True)[0]


def prepare(r, j, k, pair):
    tools = r["tools"]
    for tool in tools:
        validate(json.dumps(tool["function"]["parameters"], sort_keys=True))
    old = tokenize_example(
        tok, template, next(examples_from_messages(r["messages"], tools, j)), False
    )
    a, n, x, y = keys[k]
    if (
        not old
        or not np.array_equal(old[0], base[a : a + n])
        or not np.array_equal(old[1], base[x : x + y])
    ):
        raise ValueError("old_span")
    ms = split(r, j, pair)
    p, t = encode(ms, tools, j + 1, tok, template)
    if p.count(48) != sum(len(m.get("tool_calls") or []) for m in ms[:-1]) or p.count(
        51
    ) != sum(m["role"] == "tool" for m in ms):
        raise ValueError("history")
    prompt = tok.decode(p, False)
    for m in ms[:-1]:
        if m.get("tool_calls"):
            text = expected(m["tool_calls"]).removesuffix("<|tool_response>")
        elif m["role"] == "tool":
            text = m["content"]
        else:
            continue
        _, sep, prompt = prompt.partition(text)
        if not sep:
            raise ValueError("history_text")
    if ms[-1].get("tool_calls"):
        if tok.decode(t, False) != expected(ms[-1]["tool_calls"]):
            raise ValueError("wire")
    elif t != old[1]:
        raise ValueError("answer")
    return [p, t, ms, tools]


def shard(job):
    i, targets, pin = job
    data = Path(S[i]["path"].replace("/tokenized/", "/training/")).read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("input")
    result = []
    for u, line in enumerate(data.splitlines()):
        if u not in targets:
            continue
        j, k, pair = targets[u]
        try:
            result.append([i, u, j, "ok", k, u, *prepare(json.loads(line), j, k, pair)])
        except ERRORS as e:
            result.append(
                [i, u, j, str(e)[:40] if type(e) == ValueError else type(e).__name__]
            )
    return result


if __name__ == "__main__":
    from scripts.dfm16_v10.triage import writable

    writable()
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    pins = json.loads((V / "is-sources.json").read_text())
    groups = defaultdict(dict)
    for (i, u, j, k), f, y in rows(Q / "pairs.jsonl"):
        groups[i][u] = (j, k, [f, y])
    counts = Counter()
    with ProcessPoolExecutor(24) as pool, (Q / "prepared.jsonl").open("w") as out:
        for records in pool.map(
            shard, [(i, t, pins[str(i)]) for i, t in sorted(groups.items())]
        ):
            for record in records:
                counts[record[3]] += 1
                print(json.dumps(record), file=out)
    print(counts)
    if sum(counts.values()) != 13950:
        raise ValueError("coverage")
