"""Replay every prefix exactly and independently check the revised loss boundary."""

import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v8.recover import (
    BASE,
    ERRORS,
    LOG,
    encode,
    examples_from_messages,
    expected,
    normalize,
    tokenize_example,
    validate,
)
from scripts.dfm16_v9.judge import digest
from scripts.dfm16_v11.screen import LEGACY, P, Q, link, load, rows, writable


def prepare(data):
    (i, row, j, k, u), raw, tools, bundles = data
    for tool in tools:
        validate(json.dumps(tool["function"]["parameters"], sort_keys=True))
    old = tokenize_example(
        tok, template, next(examples_from_messages(raw, tools, j)), False
    )
    a, n, x, y = keys[k]
    if (
        not old
        or not np.array_equal(old[0], base[a : a + n])
        or not np.array_equal(old[1], base[x : x + y])
    ):
        raise ValueError("span")
    ms, proof = link(raw, tools, i in LEGACY)
    if proof != bundles:
        raise ValueError("proof")
    ms, _ = normalize({"messages": ms, "tools": tools}, strict_order=True)
    for z, m in enumerate(ms):
        if m["role"] == "assistant" and digest([ms[: z + 1], tools]) in denied:
            raise ValueError("previous_rejection")
    p, t = encode(ms, tools, len(ms) - 1, tok, template)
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
        if not text:
            raise ValueError("empty")
        _, sep, prompt = prompt.partition(text)
        if not sep:
            raise ValueError("history_text")
    if ms[-1].get("tool_calls"):
        if tok.decode(t, False) != expected(ms[-1]["tool_calls"]):
            raise ValueError("wire")
    elif t != old[1]:
        raise ValueError("answer")
    if any(v in t for v in (46, 47, 51, 105)) or 50 in t[:-1] or p.count(51) < 2:
        raise ValueError("mask")
    return [i, row, j, "ok", k, u, p, t, ms, tools]


def process(line):
    data = json.loads(line)
    try:
        return prepare(data)
    except ERRORS as e:
        return data[0][:3] + [
            str(e)[:35] if type(e) == ValueError else type(e).__name__
        ]


if __name__ == "__main__":
    writable()
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    held = set(load(P, "holds")["k"].tolist())
    denied = {
        digest([r[8], r[9]])
        for r in rows(P / "prepared.jsonl")
        if r[3] == "ok" and r[4] in held
    }
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    counts = Counter()
    with (
        ProcessPoolExecutor(24) as pool,
        (Q / "prepared.jsonl").open("w") as out,
        (Q / "candidates.jsonl").open() as src,
    ):
        for record in pool.map(process, src, chunksize=32):
            counts[record[3]] += 1
            print(json.dumps(record), file=out)
    print(counts)
    if sum(counts.values()) != 16292:
        raise ValueError("coverage")
