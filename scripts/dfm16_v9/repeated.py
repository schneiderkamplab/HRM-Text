"""Additional independent controls where operation names cannot identify a match."""

import asyncio
import json

from scripts.dfm16_v9.judge import digest, original, rows, run


def repeated():
    seen = set()
    for i in range(1020, 1060):
        for n, r in enumerate(rows(original(i))):
            ms = r["messages"]
            for j, m in enumerate(ms):
                calls = m.get("tool_calls") or []
                if len(calls) != 2:
                    continue
                results = {
                    v.get("tool_call_id"): v.get("content")
                    for v in ms[j + 1 : j + 3]
                    if v["role"] == "tool"
                }
                if (
                    len(results) != 2
                    or set(results) != {c.get("id") for c in calls}
                    or None in results
                ):
                    continue
                f = [c["function"] for c in calls]
                if f[0]["name"] != f[1]["name"]:
                    continue
                y = [results[c["id"]] for c in calls]
                key = digest(f)
                if (
                    key in seen
                    or f[0] == f[1]
                    or y[0] == y[1]
                    or not all(y)
                    or len(json.dumps([f, y])) > 2400
                ):
                    continue
                seen.add(key)
                yield [i, n, j], f, y
                if len(seen) == 300:
                    return
                break


if __name__ == "__main__":
    asyncio.run(run("repeated", list(repeated())))
