"""Find uniquely anchored parallel results and prevent repeated Dolci source exposure."""

import json
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import pyarrow.parquet as pq

from scripts.dfm16_v8.recover import (
    LEGACY,
    obj,
    original,
    parse_calls,
    tools_from_messages,
)
from scripts.dfm16_v8.recover import Q as V8
from scripts.dfm16_v9.judge import Q


def leaves(v):
    if isinstance(v, dict):
        return set().union(*(leaves(x) for x in v.values()))
    if isinstance(v, list):
        return set().union(*(leaves(x) for x in v))
    if (
        isinstance(v, str)
        and len(v.strip()) >= 3
        and v.lower()
        not in ("true", "false", "none", "null", "yes", "unknown", "default", "all")
    ):
        return {v}
    return set()


def assign(calls, results):
    a, b = [leaves(c["arguments"]) for c in calls]
    x, y = map(leaves, results)
    left, right = a - b, b - a
    if left & x and right & y and not (left & y or right & x):
        return [0, 1]
    if left & y and right & x and not (left & x or right & y):
        return [1, 0]
    return None


def repaired(i):
    return {json.loads(line)["source_id"] for line in original(i).open()}


def scan(job):
    idx, i, g, off = job
    targets = {
        row
        for k, src, u, row, j, s, *_ in map(
            json.loads, (V8 / "parts" / f"{idx}.jsonl").open()
        )
        if s == "bundle"
    }
    c = Counter()
    out = []
    if not targets:
        return c, out
    group = pq.ParquetFile(original(i)).read_row_group(g, columns=["id", "messages"])
    for row in sorted(targets):
        r = group.slice(row - off, 1).to_pylist()[0]
        ms = r["messages"]
        duplicate = r["id"] in existing
        c["existing_source_id" if duplicate else "new_source_id"] += 1
        names = [t["function"]["name"] for t in tools_from_messages(ms)]
        for j, m in enumerate(ms[:-1]):
            if not m.get("function_calls"):
                continue
            calls = parse_calls(m["function_calls"], names)
            if len(calls) < 2:
                continue
            if len(calls) != 2:
                break
            c["two"] += 1
            content = ms[j + 1]["content"]
            try:
                results = [
                    json.loads(line, object_pairs_hook=obj)
                    for line in content.splitlines()
                    if line.strip()
                ]
            except ValueError:
                break
            if len(results) != 2 or not all(isinstance(v, dict) and v for v in results):
                break
            f = [{"name": name, "arguments": args} for name, args in calls]
            order = assign(f, results)
            if order is None:
                break
            c["anchored"] += 1
            if duplicate:
                break
            c["novel_anchor"] += 1
            text = json.dumps([f, results])
            if len(text) > 4000 or re.search(
                r"@|password|api_key|access_token|phone_number", text, re.IGNORECASE
            ):
                break
            out.append([[i, row, j, order[0]], f, [results[z] for z in order]])
            break
    return c, out


if __name__ == "__main__":
    from scripts.dfm16_v9.judge import writable

    writable()
    with ProcessPoolExecutor(8) as pool:
        existing = set().union(*pool.map(repaired, range(5544, 5552)))
    jobs = [
        (z, i, g, off)
        for z, (i, start, g, off) in enumerate(
            json.loads((V8 / "jobs.json").read_text())
        )
        if i in LEGACY
    ]
    counts = Counter()
    with ProcessPoolExecutor(24) as pool, (Q / "candidates.jsonl").open("w") as f:
        for c, out in pool.map(scan, jobs):
            counts.update(c)
            for record in out:
                print(json.dumps(record), file=f)
    print(counts)
    (Q / "screen.json").write_text(json.dumps(counts))
