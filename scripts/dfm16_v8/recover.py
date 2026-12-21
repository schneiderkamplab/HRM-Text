"""Recover only verifiable source prefixes of v7 holds, preserving original draws."""

import hashlib
import json
import os
from collections import Counter, defaultdict
from functools import lru_cache
from multiprocessing import get_context

import jinja2
import numpy as np
import pyarrow.parquet as pq
from jsonschema import Draft7Validator, SchemaError
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.protocol import encode, expected, normalize, obj, parse_calls
from scripts.dfm16_v7.source import original
from scripts.tokenize_chat_template import (
    examples_from_messages,
    tokenize_example,
    tools_from_messages,
)

TAG = os.environ.get("DFM16_V8_REPLAY", "")
if (TAG and not TAG.isalnum()) or V.name != "v7":
    raise ValueError("use a fresh alphanumeric v8 replay tag and the frozen v7 parent")
NAME = "v8" + ("_" + TAG if TAG else "")
Q = V.parent / NAME
OUT = BASE.parent / ("sampled_dfm16_" + NAME)
LEGACY = (5532, 5533)
NEM = (9514, 9515)
ERRORS = (
    ValueError,
    TypeError,
    SyntaxError,
    KeyError,
    AttributeError,
    OverflowError,
    SchemaError,
)


@lru_cache(maxsize=16384)
def validate(text):
    Draft7Validator.check_schema(json.loads(text))


def bind(messages, tools):
    """Only materialize an ID for an unambiguous adjacent unary observation."""
    names = [t["function"]["name"] for t in tools]
    out = []
    for j, m in enumerate(messages):
        m = dict(m)
        if m.get("function_calls"):
            if m["role"] != "assistant" or m.get("tool_calls"):
                raise ValueError("role")
            calls = parse_calls(m.pop("function_calls"), names)
            if not calls:
                raise ValueError("empty")
            if j + 1 < len(messages):
                if len(calls) != 1:
                    raise ValueError("bundle")
                if messages[j + 1]["role"] != "environment":
                    raise ValueError("missing_result")
            m["tool_calls"] = [
                {
                    "type": "function",
                    "id": f"local_{j}_{n}",
                    "function": {"name": name, "arguments": args},
                }
                for n, (name, args) in enumerate(calls)
            ]
        if m["role"] == "environment":
            calls = out[-1].get("tool_calls") if out else None
            if not calls or len(calls) != 1 or m.get("tool_call_id"):
                raise ValueError("ambiguous")
            result = json.loads(m["content"], object_pairs_hook=obj)
            if not isinstance(result, dict) or not result:
                raise ValueError("unstructured_result")
            m.update(role="tool", tool_call_id=calls[0]["id"])
        out.append(m)
    return out


def target_text(m):
    reasoning = m.get("reasoning") or m.get("reasoning_content")
    prefix = "<|channel>thought\n" + reasoning + "\n<channel|>" if reasoning else ""
    return prefix + expected(m["tool_calls"])


def candidate(r, i, k, j):
    raw = r["messages"][: j + 1]
    tools = r.get("tools") or tools_from_messages(raw)
    for tool in tools:
        validate(json.dumps(tool["function"]["parameters"], sort_keys=True))
    if i in NEM:
        messages = [dict(m) for m in raw]
        for m in messages:
            if (
                m["role"] == "tool"
                and m.get("name") == "tool"
                and m.get("tool_call_id")
            ):
                del m["name"]
        ms, _ = normalize({"messages": messages, "tools": tools})
        p, t = encode(ms, tools, j, tok, template)
        prompt = tok.decode(p, skip_special_tokens=False)
        if p.count(51) != sum(m["role"] == "tool" for m in raw) or p.count(48) != sum(
            len(m.get("tool_calls") or []) for m in ms[:-1]
        ):
            raise ValueError("history_count")
        for m in ms[:-1]:
            if m.get("tool_calls"):
                _, sep, prompt = prompt.partition(
                    expected(m["tool_calls"]).removesuffix("<|tool_response>")
                )
                if not sep:
                    raise ValueError("history")
        if ms[j].get("tool_calls") and tok.decode(
            t, skip_special_tokens=False
        ) != target_text(ms[j]):
            raise ValueError("wire")
        return p, t
    ex = next(examples_from_messages(raw, tools, j))
    old = tokenize_example(tok, template, ex, False)
    a, n, x, y = keys[k]
    if (
        not old
        or not np.array_equal(old[0], base[a : a + n])
        or not np.array_equal(old[1], base[x : x + y])
    ):
        raise ValueError("old_span")
    ms, _ = normalize({"messages": bind(raw, tools), "tools": tools})
    p, t = encode(ms, tools, j, tok, template)
    if p.count(51) != sum(m["role"] == "tool" for m in ms):
        raise ValueError("observations")
    prompt = tok.decode(p, skip_special_tokens=False)
    for m in ms[:-1]:
        if m.get("tool_calls"):
            _, sep, prompt = prompt.partition(
                expected(m["tool_calls"]).removesuffix("<|tool_response>")
            )
            if not sep:
                raise ValueError("history")
    if ms[j].get("tool_calls"):
        if tok.decode(t, skip_special_tokens=False) != expected(ms[j]["tool_calls"]):
            raise ValueError("wire")
    elif t != old[1]:
        raise ValueError("answer")
    return p, t


def rows(i, start, end):
    if i in LEGACY:
        yield from (
            pq.ParquetFile(paths[i])
            .read_row_group(end, columns=["messages"])
            .to_pylist()
        )
    else:
        with paths[i].open("rb") as f:
            f.seek(start)
            while f.tell() < end:
                yield json.loads(f.readline())


def worker(job):
    idx, i, start, end, offset = job
    stats = Counter()
    folder = Q / "parts"
    with (
        (folder / f"{idx}.bin").open("wb") as w,
        (folder / f"{idx}.jsonl").open("w") as ledger,
    ):
        for row, r in enumerate(rows(i, start, end), offset):
            group = groups[i].get(row)
            if not group:
                continue
            blocked = False
            for j, k, u in sorted(group):
                status = "later_turn"
                pos = -1
                n = y = 0
                if not blocked:
                    try:
                        if k in flagged:
                            raise ValueError("boundary")
                        p, t = candidate(r, i, k, j)
                        a, b, x, h = keys[k]
                        if np.array_equal(p, base[a : a + b]) and np.array_equal(
                            t, base[x : x + h]
                        ):
                            status = "unchanged"
                        else:
                            if i in NEM:
                                raise ValueError("nemotron_difference")
                            n, y = len(p), len(t)
                            pos = w.tell() // 4
                            w.write(np.array(p + t, dtype="<i4").tobytes())
                            status = "typed"
                    except ERRORS as e:
                        status = (
                            str(e)[:40] if type(e) == ValueError else type(e).__name__
                        )
                        blocked = True
                print(
                    json.dumps([k, i, u, row, j, status, idx, pos, n, y]), file=ledger
                )
                stats[status] += 1
    return stats


def jobs(i):
    path = paths[i]
    offset = 0
    if i in LEGACY:
        f = pq.ParquetFile(path)
        for g in range(f.num_row_groups):
            yield i, 0, g, offset
            offset += f.metadata.row_group(g).num_rows
    else:
        with path.open("rb") as f:
            while start_data := f.read(8000000):
                start = f.tell() - len(start_data)
                data = start_data + f.readline()
                yield i, start, f.tell(), offset
                offset += data.count(b"\n")


def main():
    global groups, flagged, keys, base, tok, template, paths
    if (OUT / "metadata.json").exists():
        raise ValueError("frozen")
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    (Q / "parts").mkdir(exist_ok=True)
    paths = {i: original(i) for i in (*LEGACY, *NEM)}
    for i, path in paths.items():
        with path.open("rb") as f:
            if (
                hashlib.file_digest(f, "sha256").hexdigest()
                != json.loads((V / f"trace-{i}.json").read_text())["sha256"]
            ):
                raise ValueError("input")
    groups = {i: defaultdict(list) for i in paths}
    t = load(V, "targets")
    b = load(V, "boundary")
    flagged = set(t[np.isin(t[:, 1], NEM) & (b != 0), 0].tolist())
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
    holds = load(V, "holds")
    for k, i, u, row, j, reason in holds[np.isin(holds["i"], list(paths))].tolist():
        if i in LEGACY and reason != b"missing_call_ids":
            continue
        groups[i][row].append((j, k, u))
    tasks = [task for i in paths for task in jobs(i)]
    stats = Counter()
    print(len(tasks), flush=True)
    with get_context("fork").Pool(96) as pool:
        for n, s in enumerate(
            pool.imap_unordered(
                worker, [(z, *job) for z, job in enumerate(tasks) if job[0] in paths]
            )
        ):
            stats.update(s)
            if n % 100 == 0:
                print(n, stats.most_common(8), flush=True)
    print(stats, flush=True)
    (Q / "jobs.json").write_text(json.dumps(tasks))


if __name__ == "__main__":
    main()
