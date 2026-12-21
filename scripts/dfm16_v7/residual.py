"""Count residual heuristics and check a bounded sample of mixed SWE turns against source."""

import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.source import S, original
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example


def probe(i):
    path = Path(S[i]["path"])
    x = load(path, "resp_start")
    picks = {}
    for flag in (1, 16, 17):
        ix = np.flatnonzero((subset[:, 1] == i) & (bits == flag))
        sample = subset[ix]
        for k, _, pos in sample[sample[:, 2].argsort()[:8]]:
            u = x.searchsorted(pos - S[i]["start"])
            if x[u] + S[i]["start"] != pos:
                raise ValueError("map")
            picks[int(u)] = int(k)
    out = Counter()
    with original(i).open("rb") as f:
        for u, line in enumerate(f):
            if not picks:
                break
            if u not in picks:
                continue
            k = picks.pop(u)
            r = json.loads(line)
            ex = next(
                examples_from_messages(
                    r["messages"], r["tools"], r["target_message_index"]
                )
            )
            pair = tokenize_example(tok, template, ex, False)
            a, n, x, y = keys[k]
            if (
                pair
                and np.array_equal(pair[0], base[a : a + n])
                and np.array_equal(pair[1], base[x : x + y])
            ):
                out["native_match"] += 1
                if ex.assistant_message.get("content") and ex.assistant_message.get(
                    "tool_calls"
                ):
                    out["mixed"] += 1
            else:
                out["unresolved"] += 1
    if picks:
        raise ValueError("source length")
    return out


if __name__ == "__main__":
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    t = load(V, "targets")
    b = load(V, "boundary")
    mask = (b != 0) & ~np.isin(
        t[:, 0], np.r_[load(V, "holds")["k"], load(V, "changes")[:, 0]]
    )
    subset = t[mask]
    bits = b[mask]
    result = {"kept_flags": dict(Counter(bits.tolist()))}
    subset = subset[(subset[:, 1] >= 9536) & (subset[:, 1] <= 9567)]
    bits = b[mask][(t[mask, 1] >= 9536) & (t[mask, 1] <= 9567)]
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
    with ProcessPoolExecutor(12) as pool:
        result["swe_probe"] = dict(sum(pool.map(probe, range(9536, 9568)), Counter()))
    print(result)
    (V / "residual.json").write_text(json.dumps(result, indent=2))
