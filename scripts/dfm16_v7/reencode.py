"""Re-encode recoverable Icelandic tool histories with typed arguments."""

import hashlib
import json
import os
from multiprocessing import get_context
from pathlib import Path

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.protocol import encode, expected, normalize
from scripts.dfm16_v7.source import S
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example


def recover(r, k, j):
    ex = next(examples_from_messages(r["messages"], r["tools"], j))
    old = tokenize_example(tok, template, ex, False)
    a, n, x, y = keys[k]
    if (
        not old
        or not np.array_equal(old[0], base[a : a + n])
        or not np.array_equal(old[1], base[x : x + y])
    ):
        raise ValueError("replay")
    for m in r["messages"]:
        if m["role"] == "tool" and m.get("name") == "tool" and m.get("tool_call_id"):
            del m["name"]
    ms, tools = normalize(r)
    p, t = encode(ms, tools, j, tok, template)
    prompt = tok.decode(p, skip_special_tokens=False)
    answer = tok.decode(t, skip_special_tokens=False)
    if p.count(51) != sum(m["role"] == "tool" for m in ms[:j]):
        raise ValueError("observation_count")
    if p.count(48) != sum(len(m.get("tool_calls") or []) for m in ms[:j]):
        raise ValueError("call_count")
    for m in ms[:j]:
        if m.get("tool_calls"):
            _, sep, prompt = prompt.partition(
                expected(m["tool_calls"]).removesuffix("<|tool_response>")
            )
            if not sep:
                raise ValueError("history")
    if ms[j].get("tool_calls"):
        if answer != expected(ms[j]["tool_calls"]):
            raise ValueError("wire")
    elif t != old[1]:
        raise ValueError("answer_changed")
    return p, t


def shard(i):
    path = Path(S[i]["path"].replace("/tokenized/", "/training/"))
    rows = groups[i]
    out = []
    digest = hashlib.sha256()
    with path.open("rb") as f, (V / "is-parts" / f"{i}.bin").open("wb") as w:
        for u, line in enumerate(f):
            digest.update(line)
            if u not in rows:
                continue
            k, j, conv = rows[u]
            try:
                p, t = recover(json.loads(line), k, j)
                off = w.tell() // 4
                w.write(np.array(p + t, dtype="<i4").tobytes())
                out.append((k, i, u, j, conv, off, len(p), len(t), ""))
            except (
                TypeError,
                KeyError,
                ValueError,
                SyntaxError,
                OverflowError,
                AttributeError,
            ) as e:
                out.append(
                    (
                        k,
                        i,
                        u,
                        j,
                        conv,
                        0,
                        0,
                        0,
                        str(e)[:40] if type(e) == ValueError else type(e).__name__,
                    )
                )
    if digest.hexdigest() != pins[str(i)] or len(rows) != len(out):
        raise ValueError(i)
    return out


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    (V / "is-parts").mkdir(exist_ok=True)
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    base = load(BASE, "tokens.base")
    keys = load(LOG / "eligibility", "keys")
    pins = json.loads((V / "is-sources.json").read_text())
    bad = {
        c
        for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open())
        if r not in ("", "raw_arguments")
    }
    groups = {}
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if c not in bad:
            groups.setdefault(i, {})[u] = (k, j, c)
    print(len(groups), sum(map(len, groups.values())), flush=True)
    with get_context("fork").Pool(96) as pool, (V / "is-replay.jsonl").open("w") as f:
        for n, records in enumerate(pool.imap(shard, groups)):
            for r in records:
                print(json.dumps(r), file=f)
            if n % 100 == 0:
                print(n, flush=True)
