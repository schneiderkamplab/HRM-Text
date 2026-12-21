"""Domain-matched paired controls from separate ID-bearing repaired shards."""

import asyncio
import json
import re

from scripts.dfm16_v9.judge import digest, original, rows, run
from scripts.dfm16_v9.screen import assign


def anchored():
    seen = set()
    for i in range(5544, 5549):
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
                text = json.dumps([f, y])
                if (
                    key in seen
                    or len(text) > 4000
                    or re.search(
                        r"@|password|api_key|access_token|phone_number",
                        text,
                        re.IGNORECASE,
                    )
                    or not all(isinstance(v, dict) for v in y)
                ):
                    continue
                if assign(f, y) is None:
                    continue
                seen.add(key)
                yield [i, n, j], f, y
                if len(seen) == 300:
                    return
                break


if __name__ == "__main__":
    asyncio.run(run("anchored", list(anchored())))
