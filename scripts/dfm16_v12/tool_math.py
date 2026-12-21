"""Recompute deterministic tool results in screened histories. Diagnostic only."""

import argparse
import calendar
import json
import math
import statistics
from collections import Counter

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q


def expected(name, args):
    n = args.get("num", args.get("n", args.get("year")))
    if type(n) is int and 0 <= n <= 10**10:
        if name == "is_prime":
            return [n >= 2 and all(n % d for d in range(2, math.isqrt(n) + 1))]
        if name == "is_perfect_square":
            return [math.isqrt(n) ** 2 == n]
        if name == "is_armstrong_number":
            return [sum(int(c) ** len(str(n)) for c in str(n)) == n]
        if name in ("is_leap_year", "check_is_leap_year") and 1583 <= n <= 9999:
            return [calendar.isleap(n)]
        if name in ("calculate_factorial", "factorial") and n <= 500:
            return [math.factorial(n)]
        if name in ("fibonacci", "fibonacci_module") and n <= 1000:
            a, b = 0, 1
            for _ in range(n):
                a, b = b, a + b
            return [a]
    if name == "binary_addition":
        x, y = args.get("a"), args.get("b")
        if all(
            isinstance(s, str) and 0 < len(s) <= 256 and set(s) <= set("01")
            for s in (x, y)
        ):
            return [format(int(x, 2) + int(y, 2), "b")]
    if (
        name == "reverse_string"
        and isinstance(args.get("text"), str)
        and args["text"].isascii()
    ):
        return [args["text"][::-1]]
    if name == "is_rotation":
        x, y = args.get("str1"), args.get("str2")
        if all(isinstance(s, str) and s and s.isascii() for s in (x, y)) and (
            y in x + x
        ) == (y.lower() in (x + x).lower()):
            return [len(x) == len(y) and y in x + x]
    if name == "is_valid_parentheses":
        s = args.get("s")
        pairs = {")": "(", "]": "[", "}": "{"}
        if isinstance(s, str) and s and set(s) <= set("()[]{}"):
            stack = []
            for c in s:
                if c in pairs:
                    if not stack or stack.pop() != pairs[c]:
                        return [False]
                else:
                    stack.append(c)
            return [not stack]
    a = args.get("nums", args.get("numbers", args.get("arr")))
    if not isinstance(a, list) or not a or not all(type(x) is int for x in a):
        return []
    if name == "find_equilibrium_index":
        right = sum(a)
        left = 0
        answers = []
        for i, x in enumerate(a):
            right -= x
            if left == right:
                answers.extend([i, i + 1])
            left += x
        return answers or [-1]
    if name == "find_max_subarray_sum":
        best = running = a[0]
        for x in a[1:]:
            running = max(x, running + x)
            best = max(best, running)
        return [best, max(best, 0)]
    if name == "calculate_median":
        return [statistics.median(a)]
    if name == "sort_numbers" and type(args.get("descending")) is bool:
        return [sorted(a, reverse=args["descending"])]
    return []


def discrepancies(messages, counts):
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        for j, c in enumerate(m.get("tool_calls") or []):
            pos = i + j + 1
            if pos >= len(messages):
                continue
            result = messages[pos]
            if result["role"] != "tool" or (
                result.get("tool_call_id") and result["tool_call_id"] != c.get("id")
            ):
                raise ValueError("tool order")
            f = c["function"]
            name = f["name"].split(".")[-1]
            options = expected(name, f["arguments"])
            if not options:
                continue
            try:
                actual = json.loads(result["content"])
            except (TypeError, ValueError):
                continue
            while isinstance(actual, dict) and len(actual) == 1:
                actual = next(iter(actual.values()))
            if name == "binary_addition" and isinstance(actual, str):
                actual = actual.lstrip("0") or "0"
            if type(actual) is not type(options[0]) and not (
                type(actual) in (float, int) and type(options[0]) in (float, int)
            ):
                continue
            counts[name] += 1
            if actual not in options:
                yield [i, j, name, f["arguments"], actual, options]


def main(stage):
    root = Q / stage
    screen = root / "argument-screen.jsonl"
    selected = root / "selected.jsonl"
    if (
        file_hash(screen) != load(root / "argument-screen.json")["proposal_sha256"]
        or file_hash(selected)
        != load(root / "argument-exposure.json")["hashes"]["selected.jsonl"]
    ):
        raise ValueError("inputs")
    keep = {r["id"] for r in rows(screen)}
    counts = Counter()
    issues = []
    for r in rows(selected):
        if r[4] in keep:
            keep.remove(r[4])
            findings = list(discrepancies(r[8], counts))
            if findings:
                issues.append({"id": r[4], "issues": findings})
    if keep or not counts:
        raise ValueError("coverage")
    path = root / "tool-math-01.jsonl"
    immutable_rows(path, issues)
    report = {
        "training_ready": False,
        "checked": counts,
        "targets": len(issues),
        "flags": Counter(f[2] for r in issues for f in r["issues"]),
        "hashes": {p.name: file_hash(p) for p in (path, screen, selected)},
    }
    immutable(root / "tool-math-01.json", report)
    print(sum(counts.values()), len(issues), report["flags"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
