"""Reconstruct the first dependent target using both independently matched observations."""

import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import jinja2
import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from scripts.dfm16_v8.recover import (
    BASE,
    ERRORS,
    LOG,
    bind,
    encode,
    examples_from_messages,
    expected,
    load,
    normalize,
    original,
    tokenize_example,
    tools_from_messages,
    validate,
)
from scripts.dfm16_v8.recover import Q as V8
from scripts.dfm16_v9.decision import decide
from scripts.dfm16_v9.judge import Q
from scripts.dfm16_v9.screen import assign

OUT = BASE.parent / ("sampled_dfm16_" + Q.name)


def connect(raw, j, tools, f, results, order):
    ms = bind(raw[: j + 1], tools)
    calls = ms[-1]["tool_calls"]
    if f != [c["function"] for c in calls] or raw[j + 1]["role"] != "environment":
        raise ValueError("source")
    parts = [s for s in raw[j + 1]["content"].splitlines() if s.strip()]
    if (
        len(parts) != 2
        or [json.loads(parts[z]) for z in order] != results
        or assign(f, results) != [0, 1]
    ):
        raise ValueError("evidence")
    for call, z in zip(calls, order, strict=True):
        ms.append({"role": "tool", "tool_call_id": call["id"], "content": parts[z]})
    ms.extend(bind(raw[j + 2 :], tools))
    return normalize({"messages": ms, "tools": tools})[0]


def process(task):
    i, g, offset, items = task
    group = pq.ParquetFile(original(i)).read_row_group(g, columns=["messages", "id"])
    out = []
    for (_, row, j, z), f, results in items:
        r = group.slice(row - offset, 1).to_pylist()[0]
        raw = r["messages"][: j + 3]
        entry = [i, row, j]
        try:
            if (i, row, j + 2) not in targets:
                raise ValueError("no_held_next")
            k, u = targets[i, row, j + 2]
            tools = tools_from_messages(raw)
            for tool in tools:
                validate(json.dumps(tool["function"]["parameters"], sort_keys=True))
            ms = connect(raw, j, tools, f, results, [z, 1 - z])
            ex = next(examples_from_messages(raw, tools, j + 2))
            old = tokenize_example(tok, template, ex, False)
            a, b, x, y = keys[k]
            if (
                not old
                or not np.array_equal(old[0], base[a : a + b])
                or not np.array_equal(old[1], base[x : x + y])
            ):
                raise ValueError("source_replay")
            p, t = encode(ms, tools, len(ms) - 1, tok, template)
            if p.count(48) != sum(
                len(m.get("tool_calls") or []) for m in ms[:-1]
            ) or p.count(51) != sum(m["role"] == "tool" for m in ms):
                raise ValueError("history")
            prompt = tok.decode(p, skip_special_tokens=False)
            for m in ms[:-1]:
                if m.get("tool_calls"):
                    _, sep, prompt = prompt.partition(
                        expected(m["tool_calls"]).removesuffix("<|tool_response>")
                    )
                    if not sep:
                        raise ValueError("history_call")
                if m["role"] == "tool":
                    _, sep, prompt = prompt.partition(m["content"])
                    if not sep:
                        raise ValueError("history_result")
            if ms[-1].get("tool_calls"):
                if tok.decode(t, skip_special_tokens=False) != expected(
                    ms[-1]["tool_calls"]
                ):
                    raise ValueError("wire")
            elif t != old[1]:
                raise ValueError("answer")
            out.append(entry + ["ok", k, u, p, t, ms, tools])
        except ERRORS as e:
            out.append(
                entry + [str(e)[:35] if type(e) == ValueError else type(e).__name__]
            )
    return out


if __name__ == "__main__":
    from scripts.dfm16_v9.judge import writable

    writable()
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    if (OUT / "metadata.json").exists():
        raise ValueError("frozen")
    items = decide()
    targets = {
        (int(r["i"]), int(r["row"]), int(r["turn"])): (int(r["k"]), int(r["u"]))
        for r in load(V8, "holds")
        if r["i"] in (5532, 5533)
    }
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
    tasks = []
    for i in [5532, 5533]:
        file = pq.ParquetFile(original(i))
        offset = 0
        for g in range(file.num_row_groups):
            end = offset + file.metadata.row_group(g).num_rows
            subset = [r for r in items if r[0][0] == i and offset <= r[0][1] < end]
            if subset:
                tasks.append((i, g, offset, subset))
            offset = end
    with ProcessPoolExecutor(20) as pool:
        records = [r for group in pool.map(process, tasks) for r in group]
    print(Counter(r[3] for r in records))
    (Q / "prepared.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
