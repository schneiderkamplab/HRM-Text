"""Audit structured Icelandic Dolci conversations using original target indexes."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_v7.census import V, load
from scripts.dfm16_v7.protocol import expected, normalize
from scripts.dfm16_v7.source import S
from scripts.tokenize_chat_template import normalize_message


def check(i):
    src = Path(S[i]["path"])
    path = Path(str(src).replace("/tokenized/", "/training/"))
    if (
        path.stat().st_size
        != json.loads((src / "metadata.json").read_text())["source_size"]
    ):
        raise ValueError("size")
    x = load(src, "resp_start")
    group = by[i]
    pos = x.searchsorted(group[:, 2] - S[i]["start"])
    if not np.array_equal(x[pos], group[:, 2] - S[i]["start"]):
        raise ValueError("offset")
    selected = {int(u): int(k) for u, k in zip(pos, group[:, 0], strict=True)}
    records = []
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for u, line in enumerate(f):
            digest.update(line)
            if u not in selected:
                continue
            k = selected[u]
            r = json.loads(line)
            j = r["target_message_index"]
            user = next((m for m in r["messages"] if m["role"] == "user"), None)
            conv = hashlib.sha256(
                json.dumps([user, r.get("tools")], sort_keys=True).encode()
            ).hexdigest()[:32]
            reason = ""
            try:
                for message in r["messages"]:
                    if (
                        message.get("role") == "tool"
                        and message.get("name") == "tool"
                        and message.get("tool_call_id")
                    ):
                        del message["name"]
                ms, _ = normalize(r)
                if ms[j]["role"] != "assistant":
                    raise ValueError("role")
                for m, raw in zip(ms, r["messages"], strict=True):
                    if m.get("tool_calls"):
                        expected(m["tool_calls"])
                        if normalize_message(raw).get("tool_calls") != m["tool_calls"]:
                            raise ValueError("raw_arguments")
            except (
                TypeError,
                KeyError,
                ValueError,
                SyntaxError,
                AttributeError,
                OverflowError,
            ) as e:
                reason = str(e)[:42] if type(e) == ValueError else type(e).__name__
            if k in flagged:
                reason = "role_boundary"
            records.append((k, i, u, j, conv, reason))
    if u + 1 != len(x):
        raise ValueError(("count", i, u + 1, len(x)))
    return digest.hexdigest(), records


if __name__ == "__main__":
    from collections import Counter

    t = load(V, "targets")
    b = load(V, "boundary")
    flagged = set(t[b >= 32, 0].tolist())
    subset = t[
        np.isin(t[:, 1], [i for i, r in enumerate(S) if "hafsteinn" in r["source"]])
    ]
    subset = subset[subset[:, 1].argsort()]
    by = {
        int(g[0, 1]): g
        for g in np.split(subset, np.flatnonzero(np.diff(subset[:, 1])) + 1)
    }
    hashes = {}
    with ProcessPoolExecutor(48) as pool, (V / "is.jsonl").open("w") as f:
        c = Counter()
        for i, (h, records) in zip(by, pool.map(check, by), strict=True):
            hashes[i] = h
            for record in records:
                c[record[-1]] += 1
                print(json.dumps(record), file=f)
            if len(hashes) % 200 == 0:
                print(i, c.most_common(6), flush=True)
    (V / "is-sources.json").write_text(json.dumps(hashes))
    print(c.most_common(15))
