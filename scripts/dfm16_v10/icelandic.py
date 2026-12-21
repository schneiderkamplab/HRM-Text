"""Find split candidates in bundled Icelandic observations without assuming order."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from scripts.dfm16_v7.protocol import obj, typed
from scripts.dfm16_v8.recover import ERRORS
from scripts.dfm16_v9.screen import assign
from scripts.dfm16_v10.triage import Q, S, V, rows


def inspect(record, j):
    ms = record["messages"]
    if (
        j != len(ms) - 1
        or j != record["target_message_index"]
        or j < 2
        or ms[j]["role"] != "assistant"
    ):
        return "target", None
    call, obs = ms[j - 2 : j]
    calls = call.get("tool_calls") or []
    if len(calls) < 2 or call["role"] != "assistant" or obs["role"] != "tool":
        return "earlier_or_other", None
    lines = obs["content"].splitlines()
    if len(lines) != len(calls):
        return "count", None
    if len(lines) != 2:
        return "larger_bundle", None
    if (
        not calls[0].get("id")
        or not calls[1].get("id")
        or calls[0]["id"] == calls[1]["id"]
        or obs.get("tool_call_id") != calls[0]["id"]
        or obs.get("name") not in (None, "tool", calls[0]["function"]["name"])
    ):
        return "id", None
    results = [json.loads(line, object_pairs_hook=obj) for line in lines]
    if not all(isinstance(v, dict) and v for v in results):
        return "shape", None
    f = [
        {"name": c["function"]["name"], "arguments": typed(c["function"]["arguments"])}
        for c in calls
    ]
    order = assign(f, results)
    if order != [0, 1]:
        return "conflict" if order else "no_anchor", None
    if len(json.dumps([f, results])) > 4000 or re.search(
        r"@|password|api_key|access_token|phone_number",
        json.dumps([ms, record["tools"]]),
        re.IGNORECASE,
    ):
        return "screen", None
    return "candidate", [f, results]


def shard(job):
    i, targets, pin = job
    data = Path(S[i]["path"].replace("/tokenized/", "/training/")).read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("source changed")
    result = []
    for u, line in enumerate(data.splitlines()):
        if u not in targets:
            continue
        k, j = targets[u]
        try:
            reason, pair = inspect(json.loads(line), j)
        except ERRORS as e:
            reason, pair = type(e).__name__, None
        result.append(([i, u, j, k], reason, pair))
    if len(result) != len(targets):
        raise ValueError("coverage")
    return result


if __name__ == "__main__":
    from scripts.dfm16_v10.triage import writable

    writable()
    pins = json.loads((V / "is-sources.json").read_text())
    groups = defaultdict(dict)
    for k, i, u, row, j, g, r in rows(Q / "holds.jsonl"):
        if g == "icelandic" and r == "missing_result":
            groups[i][u] = (k, j)
    counts = Counter()
    with (
        ProcessPoolExecutor(24) as pool,
        (Q / "is-screen.jsonl").open("w") as out,
        (Q / "pairs.jsonl").open("w") as pairs,
    ):
        for records in pool.map(
            shard, [(i, t, pins[str(i)]) for i, t in sorted(groups.items())]
        ):
            for key, reason, pair in records:
                counts[reason] += 1
                print(json.dumps([key, reason]), file=out)
                if pair:
                    print(json.dumps([key, *pair]), file=pairs)
    if sum(counts.values()) != 334536:
        raise ValueError("partition")
    print(counts)
    (Q / "is-screen.json").write_text(json.dumps(counts, indent=2))
