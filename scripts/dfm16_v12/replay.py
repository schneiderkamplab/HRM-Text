"""Reproduce the original spans before evaluating synthetic permutations."""

import json
import os
import time
from collections import Counter
from multiprocessing import Pool

import jinja2
from tokenizers import Tokenizer

from scripts.dfm16_v11 import prepare as prep
from scripts.dfm16_v11 import screen
from scripts.dfm16_v12.bind import variants
from scripts.dfm16_v12.unique import LOG, OUT, P, Q, load, rows


def init():
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    prep.tok = Tokenizer.from_file(
        json.loads((OUT / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    prep.template = jinja2.Environment().from_string(
        (OUT / "chat_template.jinja").read_text()
    )
    prep.keys = load(LOG / "eligibility", "keys")
    prep.base = load(OUT, "tokens.base")
    held = set(load(P, "holds")["k"].tolist())
    prep.denied = {
        prep.digest([r[8], r[9]])
        for path in (screen.P, P)
        for r in rows(path / "prepared.jsonl")
        if r[3] == "ok" and r[4] in held
    }
    screen.anchor = lambda f, y: True


def process(line):
    r = prep.process(line)
    if r[3] != "ok":
        return r
    try:
        n = len(list(variants(r[8])))
    except ValueError as e:
        return r[:3] + [str(e)]
    if n < 2:
        return r[:3] + ["equal"]
    return r + [n]


def lines():
    with (Q / "orders.jsonl").open() as f:
        while True:
            pos = f.tell()
            line = f.readline()
            if line.endswith("\n"):
                yield line
            elif (Q / "orders.json").exists():
                f.seek(pos)
                yield from f
                break
            else:
                f.seek(pos)
                time.sleep(1)


if __name__ == "__main__":
    init()
    counts = Counter()
    with (
        Pool(16) as pool,
        (Q / "bindings.jsonl").open("w") as out,
        (Q / "binding-status.jsonl").open("w") as ledger,
    ):
        for r in pool.imap(process, lines(), chunksize=32):
            counts[r[3]] += 1
            print(json.dumps(r[:4]), file=ledger)
            if r[3] == "ok":
                print(json.dumps(r), file=out)
    expected = (
        sum(
            c["candidate"] for c in json.loads((Q / "orders.json").read_text()).values()
        )
        - 889
    )
    if sum(counts.values()) != expected:
        raise ValueError("coverage")
    (Q / "bindings.json").write_text(json.dumps(counts))
