"""Check structured outputs in the saved delivery patch, including prior turns."""

import json
import math
import os
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_deliverables import BASE, ROOT

CONTRACTS = {
    "can_attend_all_meetings": "Determines if a person can attend all meetings "
    "given a list of meeting time intervals.",
    "count_occurrences": "Counts the occurrences of each element in a list and "
    "returns a dictionary with the counts.",
    "fibonacci_numbers": "Generates the first n Fibonacci numbers.",
    "find_pairs_with_sum": "Finds all pairs of integers in a list that sum up to "
    "a target value.",
    "longest_common_prefix": "Finds the longest common prefix among a list of strings.",
    "matrix_multiply": "Multiplies two matrices.",
    "merge_dictionaries": "Merges two dictionaries into a single dictionary.",
    "min_meeting_rooms": "Finds the minimum number of meeting rooms required to "
    "accommodate all meetings.",
    "prime_factorization": "Computes the prime factorization of a positive integer.",
    "remove_duplicates": "Removes duplicate elements from a list while preserving "
    "the order.",
}


def ints(xs):
    return isinstance(xs, list) and all(type(x) is int for x in xs)


def correct(name, a, result):
    if name == "find_pairs_with_sum":
        xs, t = a.get("nums"), a.get("target")
        if (
            not ints(xs)
            or type(t) is not int
            or not isinstance(result, list)
            or not all(ints(pair) and len(pair) == 2 for pair in result)
        ):
            return None
        counts = Counter(xs)
        expected = {}
        for x, n in counts.items():
            y = t - x
            if y < x or y not in counts or (x == y and n == 1):
                continue
            expected[x, y] = n * counts[y] if x != y else n * (n - 1) // 2
        actual = Counter(tuple(sorted(p)) for p in result)
        return actual.keys() == expected.keys() and all(
            actual[k] <= n for k, n in expected.items()
        )
    if name == "matrix_multiply":
        x, y = a.get("matrix_a"), a.get("matrix_b")
        for m in (x, y, result):
            if (
                not isinstance(m, list)
                or not m
                or not all(ints(r) and r and len(r) == len(m[0]) for r in m)
            ):
                return None
        if len(x[0]) != len(y) or len(x) * len(y) * len(y[0]) > 1000000:
            return None
        return result == [
            [
                sum(u * v for u, v in zip(r, c, strict=True))
                for c in zip(*y, strict=True)
            ]
            for r in x
        ]
    if name in ("can_attend_all_meetings", "min_meeting_rooms"):
        spans = a.get("intervals")
        if not isinstance(spans, list) or not all(
            ints(p) and len(p) == 2 and p[0] < p[1] for p in spans
        ):
            return None
        options = []
        for tie in (1, -1):
            peak = active = 0
            for _, delta in sorted(
                [(s, 1) for s, _ in spans] + [(e, -1) for _, e in spans],
                key=lambda p: (p[0], tie * p[1]),
            ):
                active += delta
                peak = max(active, peak)
            options.append(peak if name == "min_meeting_rooms" else peak <= 1)
        return result in options if type(result) is type(options[0]) else None
    if name == "longest_common_prefix":
        xs = a.get("strs")
        if (
            isinstance(xs, list)
            and xs
            and all(isinstance(s, str) for s in xs)
            and isinstance(result, str)
        ):
            return result == os.path.commonprefix(xs)
    if name == "prime_factorization":
        n = a.get("number")
        if type(n) is int and 2 <= n <= 10**10 and ints(result) and len(result) < 100:
            return (
                all(2 <= p <= n for p in result)
                and math.prod(result) == n
                and all(all(p % d for d in range(2, math.isqrt(p) + 1)) for p in result)
            )
    if name == "fibonacci_numbers":
        n = a.get("n")
        if type(n) is int and 1 <= n <= 1000 and ints(result):
            seq = [0, 1]
            for _ in range(n):
                seq.append(seq[-1] + seq[-2])
            return result in (seq[:n], seq[1 : n + 1])
    if name == "merge_dictionaries":
        x, y = a.get("dict1"), a.get("dict2")
        if all(isinstance(v, dict) for v in (x, y, result)):
            return result in (x | y, y | x)
    xs = a.get("lst")
    if isinstance(xs, list) and all(type(x) in (str, int) for x in xs):
        if name == "remove_duplicates" and isinstance(result, list):
            return result == list(dict.fromkeys(xs))
        if name == "count_occurrences" and isinstance(result, dict):
            return result == dict(Counter(map(str, xs)))
    return None


def check(ms, tools, counts):
    specs = {t["function"]["name"]: t["function"].get("description") for t in tools}
    for i, m in enumerate(ms[:-1]):
        for j, c in enumerate(m.get("tool_calls") or []):
            f = c["function"]
            name = f["name"].split(".")[-1]
            if name not in CONTRACTS or specs.get(f["name"]) != CONTRACTS[name]:
                continue
            reply = ms[i + j + 1]
            if reply["role"] != "tool" or (
                reply.get("tool_call_id") and reply["tool_call_id"] != c.get("id")
            ):
                raise ValueError("tool order")
            try:
                value = json.loads(reply["content"])
            except (TypeError, ValueError):
                continue
            while isinstance(value, dict) and len(value) == 1:
                if name in (
                    "count_occurrences",
                    "merge_dictionaries",
                ) and not isinstance(next(iter(value.values())), dict):
                    break
                value = next(iter(value.values()))
            valid = correct(name, f["arguments"], value)
            if valid is not None:
                counts[name] += 1
                if not valid:
                    yield [i, j, name, f["arguments"], value, digest(ms[: i + j + 2])]


def main():
    root = ROOT / "delivery-screened-01"
    src = root / "patch-493980"
    selected = ROOT / "selected.jsonl"
    pins = {
        root / "receipt.json": load(root / "checked.json")["receipt"],
        src / "loader.json": load(root / "receipt.json")["loader"],
        src / "rows.npy": load(src / "loader.json")["indices_sha256"],
        selected: load(BASE / "continuity.json")["sha256"][selected.name],
    }
    if any(file_hash(f) != h for f, h in pins.items()):
        raise ValueError("input drift")
    keep = set(np.load(src / "rows.npy", "r")[:, 0].tolist())
    if len(keep) != load(root / "checked.json")["rows"]:
        raise ValueError("row coverage")
    counts = Counter()
    problems = []
    for r in rows(selected):
        if r[4] in keep:
            keep.remove(r[4])
            issues = list(check(r[8], r[9], counts))
            if issues:
                problems.append({"id": r[4], "source": r[:3], "issues": issues})
    if keep or not counts:
        raise ValueError("missing")
    path = root / "collections-01.jsonl"
    immutable_rows(path, problems)
    flags = Counter(x[2] for r in problems for x in r["issues"])
    immutable(
        path.with_suffix(".json"),
        {
            "training_ready": False,
            "targets": len(problems),
            "flags": flags,
            "checked": counts,
            "findings": file_hash(path),
            "pins": {str(p): h for p, h in pins.items()},
        },
    )
    print(len(problems), sum(counts.values()), flags)


if __name__ == "__main__":
    main()
