"""Audit standalone orphan reasoning delimiters, keeping quoted or balanced text separate."""

import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE
from scripts.dfm16_v11.screen import PARENT, Q, S, load, writable

END = re.compile(r"(?m)^[ \t]*</think>[ \t]*(?=\r?$|<turn\|>)")
START = re.compile(r"(?m)^[ \t]*<think>[ \t]*(?=\r?$)")


def classify(text):
    if not any(t in text for t in ("<think>", "</think>")):
        return "none"
    if text.count("<think>") == text.count("</think>"):
        return "balanced"
    if text.count(chr(96) * 3) % 2:
        return "inspect"
    if END.search(text) and "<think>" not in text:
        return "orphan_close"
    if START.match(text) and "</think>" not in text:
        return "orphan_open"
    return "inspect"


def scan(start):
    out = []
    for k, i, raw, a, n, x, y in table[start : start + 2000].tolist():

        def extract(pos, size):
            data, offset = (base, 0) if pos < len(base) else (suffix, len(base))
            ids = data[pos - offset : pos - offset + size].tolist()
            if 36345 not in ids:
                return "none"
            return classify(tok.decode(ids, False))

        p, t = extract(a, n), extract(x, y)
        if p != "none" or t != "none":
            out.append([k, i, raw, p, t])
    return out


if __name__ == "__main__":
    writable()
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    table = load(Q, "think-targets")
    base = load(PARENT, "tokens.base")
    suffix = load(PARENT, "tokens.suffix")
    stats = defaultdict(Counter)
    with ProcessPoolExecutor(20) as pool, (Q / "boundaries.jsonl").open("w") as out:
        for records in pool.map(scan, range(0, len(table), 2000)):
            for k, i, raw, p, t in records:
                name = S[i]["source"].split("__")[0] if i < len(S) else "suffix"
                stats[name][p + "/" + t] += 1
                print(json.dumps([k, i, raw, p, t]), file=out)
    print(sum(stats.values(), Counter()))
    (Q / "boundaries.json").write_text(json.dumps(stats, indent=2, sort_keys=True))
