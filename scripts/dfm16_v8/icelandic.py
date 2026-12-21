"""Recheck each held prefix independently of the v7 first-user grouping proxy."""

import hashlib
import json
import os
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7 import reencode
from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.source import S
from scripts.dfm16_v8.recover import ERRORS, OUT, Q, validate


def worker(i):
    path = Path(S[i]["path"].replace("/tokenized/", "/training/"))
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pins[str(i)]:
        raise ValueError("input")
    stats = Counter()
    idx = 100000 + i
    with (
        (Q / "parts" / f"{idx}.bin").open("wb") as w,
        (Q / "parts" / f"{idx}.jsonl").open("w") as ledger,
    ):
        for u, line in enumerate(data.splitlines()):
            if u not in groups[i]:
                continue
            k, j = groups[i][u]
            r = json.loads(line)
            n = y = 0
            pos = -1
            try:
                if j != len(r["messages"]) - 1 or j != r["target_message_index"]:
                    raise ValueError("prefix")
                for t in r["tools"]:
                    validate(json.dumps(t["function"]["parameters"], sort_keys=True))
                p, t = reencode.recover(r, k, j)
                a, b, x, h = reencode.keys[k]
                if np.array_equal(p, reencode.base[a : a + b]) and np.array_equal(
                    t, reencode.base[x : x + h]
                ):
                    status = "unchanged"
                else:
                    n, y = len(p), len(t)
                    pos = w.tell() // 4
                    w.write(np.array(p + t, dtype="<i4").tobytes())
                    status = "typed"
            except ERRORS as e:
                status = str(e)[:40] if type(e) == ValueError else type(e).__name__
            print(json.dumps([k, i, u, u, j, status, idx, pos, n, y]), file=ledger)
            stats[status] += 1
    if sum(stats.values()) != len(groups[i]):
        raise ValueError("coverage")
    return stats


if __name__ == "__main__":
    if (OUT / "metadata.json").exists():
        raise ValueError("frozen")
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    (Q / "parts").mkdir(exist_ok=True)
    pins = json.loads((V / "is-sources.json").read_text())
    reencode.keys = load(LOG / "eligibility", "keys")
    reencode.base = load(BASE, "tokens.base")
    reencode.tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    reencode.template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    groups = defaultdict(dict)
    held = set(load(V, "holds")["k"])
    for k, i, u, j, c, r in map(json.loads, (V / "is.jsonl").open()):
        if k in held and r in ("", "raw_arguments"):
            groups[i][u] = (k, j)
    stats = Counter()
    with get_context("fork").Pool(32) as pool:
        for s in pool.imap_unordered(worker, groups):
            stats.update(s)
    print(stats)
    (Q / "is-jobs.json").write_text(json.dumps(list(groups)))
