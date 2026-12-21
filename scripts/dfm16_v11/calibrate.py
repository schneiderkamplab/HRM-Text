"""Blind multi-call controls with separate ID-bearing references and no candidate overlap."""

import asyncio
import json
import re
from collections import Counter

from scripts.dfm16_v9 import judge
from scripts.dfm16_v11.review import assess, digest, requests
from scripts.dfm16_v11.screen import Q, anchor, original, rows, writable


def controls():
    seen = {
        digest(f) for key, raw, tools, bs in rows(Q / "candidates.jsonl") for f, y in bs
    }
    n = 0
    for i in [5549, 5550, 5551, 5548, 5547, 5546, 5545, 5544]:
        for row, r in enumerate(judge.rows(original(i))):
            ms = r["messages"]
            for j, m in enumerate(ms):
                calls = m.get("tool_calls") or []
                if len(calls) < 3:
                    continue
                results = {
                    z.get("tool_call_id"): z.get("content")
                    for z in ms[j + 1 : j + 1 + len(calls)]
                    if z["role"] == "tool"
                }
                if (
                    None in results
                    or set(results) != {c.get("id") for c in calls}
                    or len(results) != len(calls)
                ):
                    continue
                f = [c["function"] for c in calls]
                y = [results[c["id"]] for c in calls]
                text = json.dumps([f, y])
                if (
                    digest(f) in seen
                    or len(text) > 4000
                    or re.search(
                        r"@|password|api_key|access_token|phone_number",
                        text,
                        re.IGNORECASE,
                    )
                    or not all(isinstance(v, dict) and v for v in y)
                    or not anchor(f, y)
                ):
                    continue
                seen.add(digest(f))
                yield [[digest([i, row, j]), i, row, j], f, y]
                n += 1
                if n == 300:
                    return
                break


def validate(data):
    good = assess("controls", data)
    stats = Counter((k, v) for s, m, k, h, v in rows(Q / "controls.jsonl"))
    print(len(good), len(data), stats, flush=True)
    by = {}
    for s, m, k, h, v in rows(Q / "controls.jsonl"):
        by.setdefault(s[0], {})[m, k] = v
    for votes in by.values():
        for kind in ("swap", "ambiguous"):
            if all(votes[m, kind] == "accept" for m in judge.MODELS):
                raise ValueError("joint false positive")
    if len(data) != 300 or len(good) < 240:
        raise ValueError("control coverage")
    return {
        "controls": len(data),
        "passed": len(good),
        "sizes": Counter(len(f) for s, f, y in data),
    }


if __name__ == "__main__":
    writable()
    judge.Q = Q
    data = list(controls())
    print(len(data), flush=True)
    asyncio.run(judge.run("controls", data, requests))
    (Q / "calibration.json").write_text(json.dumps(validate(data), indent=2))
