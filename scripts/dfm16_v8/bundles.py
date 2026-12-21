"""Look for explicit result keys on legacy Dolci bundles, without relying on order."""

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import pyarrow.parquet as pq

from scripts.dfm16_v8.recover import (
    LEGACY,
    Q,
    obj,
    original,
    parse_calls,
    tools_from_messages,
)


def audit(job):
    idx, i, g, offset = job
    targets = {
        row
        for k, src, u, row, j, s, *_ in map(
            json.loads, (Q / "parts" / f"{idx}.jsonl").open()
        )
        if s == "bundle"
    }
    c = Counter()
    if not targets:
        return c
    group = pq.ParquetFile(original(i)).read_row_group(g, columns=["messages"])
    for row in targets:
        ms = group.slice(row - offset, 1).to_pylist()[0]["messages"]
        names = [t["function"]["name"] for t in tools_from_messages(ms)]
        for j, m in enumerate(ms[:-1]):
            if not m.get("function_calls"):
                continue
            calls = parse_calls(m["function_calls"], names)
            if len(calls) < 2:
                continue
            c["bundle"] += 1
            if len({name for name, args in calls}) != len(calls):
                c["repeated_name"] += 1
            if ms[j + 1]["role"] != "environment":
                c["no_adjacent_observation"] += 1
                break
            content = ms[j + 1]["content"]
            if "call_id" in (content or ""):
                c["mentions_call_id"] += 1
            if "call_id" in m or "tool_call_id" in ms[j + 1]:
                c["source_ids"] += 1
            try:
                r = json.loads(content, object_pairs_hook=obj)
            except (TypeError, ValueError):
                c["not_json"] += 1
                try:
                    parts = [
                        json.loads(line, object_pairs_hook=obj)
                        for line in content.splitlines()
                        if line.strip()
                    ]
                    if len(parts) == len(calls):
                        c["newline_result_count_matches"] += 1
                except (TypeError, ValueError, AttributeError):
                    pass
            else:
                c[type(r).__name__] += 1
                if (
                    isinstance(r, dict)
                    and set(r) == {name for name, args in calls}
                    and len(r) == len(calls)
                ):
                    c["exact_name_keys"] += 1
                if isinstance(r, list) and len(r) == len(calls):
                    c["equal_length_list"] += 1
            break
    return c


if __name__ == "__main__":
    jobs = [
        (z, i, g, off)
        for z, (i, start, g, off) in enumerate(
            json.loads((Q / "jobs.json").read_text())
        )
        if i in LEGACY
    ]
    with ProcessPoolExecutor(24) as pool:
        c = sum(pool.map(audit, jobs), Counter())
    print(c)
    (Q / "bundles.json").write_text(json.dumps(c))
