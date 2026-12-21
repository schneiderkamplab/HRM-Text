"""Trace flagged ToolMind, AgentGym and Nemotron Pivot draws by exact native span rather than filtered ordinal."""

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
    examples_from_messages,
    normalize,
    target_text,
    tokenize_example,
    validate,
)
from scripts.dfm16_v10.triage import LOG, Q, S, load, rows


def digest(p, t):
    return hashlib.sha256(
        len(p).to_bytes(8, "little")
        + np.asarray(p, dtype="<i4").tobytes()
        + np.asarray(t, dtype="<i4").tobytes()
    ).digest()


def check(r, j, p, t):
    raw = r["messages"][: j + 1]
    tools = r["tools"]
    ex = next(examples_from_messages(raw, tools, j))
    if not any(
        (pair := tokenize_example(tok, template, ex, think))
        and np.array_equal(pair[0], p)
        and np.array_equal(pair[1], t)
        for think in [True, False]
    ):
        return "replay"
    for tool in tools:
        validate(json.dumps(tool["function"]["parameters"], sort_keys=True))
    ms, _ = normalize({"messages": raw, "tools": tools})
    prompt = tok.decode(p.tolist(), False)
    if np.count_nonzero(p == 51) != sum(
        m["role"] == "tool" for m in ms
    ) or np.count_nonzero(p == 48) != sum(
        len(m.get("tool_calls") or []) for m in ms[:-1]
    ):
        return "history_count"
    for m in ms[:-1]:
        if m.get("tool_calls"):
            text = (
                target_text(m).removesuffix("<|tool_response>").split("<channel|>")[-1]
            )
        elif m["role"] == "tool":
            text = m["content"]
        else:
            continue
        if not text:
            return "empty_history"
        _, sep, prompt = prompt.partition(text)
        if not sep:
            return "history_text"
    if ms[-1].get("tool_calls") and tok.decode(t.tolist(), False) != target_text(
        ms[-1]
    ):
        return "call_wire"
    if t[-1] not in (107, 50) or 51 in t or 50 in t[:-1]:
        return "mask"
    return "exact"


def worker(job):
    i, targets = job
    root = Path(S[i]["path"])
    if S[i]["source"] == "AgentGym/AgentTraj-L":
        orig = root
    else:
        part = next(
            a
            for a in json.loads((root.parent.parent / "prepared.json").read_text())[
                "parts"
            ]
            if a["path"] == str(root)
        )
        orig = Path(part["original_path"])
    src = Path(str(orig).replace("/tokenized/", "/input/"))
    data = src.read_bytes()
    if len(data) != json.loads((orig / "metadata.json").read_text())["source_size"]:
        raise ValueError("size")
    z = load(orig, "tokens")
    idx = defaultdict(list)
    for ordinal, (a, n, x, y) in enumerate(
        zip(
            *(
                load(orig, f)
                for f in ("inst_start", "inst_len", "resp_start", "resp_len")
            ),
            strict=True,
        )
    ):
        idx[digest(z[a : a + n], z[x : x + y])].append(ordinal)
    mapping = []
    records = list(map(json.loads, data.splitlines()))
    for row, r in enumerate(records):
        for j, m in enumerate(r["messages"]):
            if (
                r.get("target_message_index") in (None, j)
                and m["role"] == "assistant"
                and ((m.get("content") or "").strip() or m.get("tool_calls"))
            ):
                mapping.append((row, j))
    out = []
    for u, k, b in targets:
        a, n, x, y = keys[k]
        p, t = base[a : a + n], base[x : x + y]
        hits = idx[digest(p, t)]
        row = j = -1
        status = "ambiguous" if hits else "missing"
        if len(hits) == 1 and len(mapping) == len(load(orig, "inst_len")):
            row, j = mapping[hits[0]]
            try:
                status = check(records[row], j, p, t)
            except ERRORS as e:
                status = str(e)[:45] if type(e) == ValueError else type(e).__name__
        out.append([i, u, k, b, row, j, status])
    return out, [i, str(src), hashlib.sha256(data).hexdigest()]


def family(i):
    name = S[i]["source"]
    if name.startswith("nvidia/Nemotron-RL-Agentic-") and "Pivot" in name:
        return "pivot"
    return {"AgentGym/AgentTraj-L": "agentgym", "Nanbeige/ToolMind": "toolmind"}.get(
        name
    )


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
    groups = defaultdict(list)
    for i, u, k, s, b in rows(Q / "flag-states.jsonl"):
        if family(i) and s.startswith("boundary_"):
            groups[i].append((u, k, b))
    counts = Counter()
    with (
        ProcessPoolExecutor(24) as pool,
        (Q / "structured.jsonl").open("w") as out,
        (Q / "structured-pins.jsonl").open("w") as pins,
    ):
        for records, pin in pool.map(worker, sorted(groups.items())):
            print(json.dumps(pin), file=pins)
            for record in records:
                counts[record[-1]] += 1
                print(json.dumps(record), file=out)
    print(counts)
