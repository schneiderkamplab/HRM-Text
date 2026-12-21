"""Blind comparison of synthetic assignments using complete conversations."""

import asyncio
import json
from itertools import permutations, product

from scripts.dfm16_v9 import judge
from scripts.dfm16_v12.unique import Q, original, rows


def variants(ms):
    groups = []
    for i, m in enumerate(ms):
        n = len(m.get("tool_calls") or [])
        if n < 2 or i == len(ms) - 1:
            continue
        obs = ms[i + 1 : i + 1 + n]
        if [o.get("tool_call_id") for o in obs] != [c["id"] for c in m["tool_calls"]]:
            raise ValueError("ids")
        if n > 6:
            raise ValueError("large")
        options = {}
        for perm in permutations(range(n)):
            key = tuple(json.dumps(obs[x]["content"], sort_keys=True) for x in perm)
            options.setdefault(key, perm)
            if len(options) > 6:
                raise ValueError("large")
        groups.append((i + 1, list(options.values())))
    if not groups:
        raise ValueError("missing")
    for idx, comb in enumerate(product(*(v for i, v in groups))):
        if idx >= 6:
            raise ValueError("large")
        bound = ms.copy()
        for (start, _), perm in zip(groups, comb, strict=True):
            for dest, src in enumerate(perm):
                bound[start + dest] = dict(
                    ms[start + dest], content=ms[start + src]["content"]
                )
        yield comb, bound


def requests(items):
    for source, ms, tools in items:
        for index, (perm, bound) in enumerate(variants(ms)):
            for model in judge.MODELS:
                req = judge.payload({"messages": bound, "tools": tools}, model)
                req["messages"][0]["content"] += (
                    " These are synthetic tool outputs. Treat tool_call_id as the explicit binding. Check each result against its call and arguments and verify every subsequent answer and action against those exact bindings. Reject swapped attributions or unsupported comparisons. Do not require external truth or echoed identifiers. A final assistant tool call may await its result."
                )
                yield [source, model, index, judge.digest(req)], req


if __name__ == "__main__":
    r = next(rows(original(5544)))
    judge.Q = Q
    asyncio.run(
        judge.run("weather", [([5544, 0, 5], r["messages"][:6], r["tools"])], requests)
    )
