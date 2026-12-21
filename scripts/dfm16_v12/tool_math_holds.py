"""Propose holds for contradictory deterministic results with reviewed contracts."""

import argparse
from collections import Counter

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import tool_arithmetic, tool_math
from scripts.dfm16_v12.pool import Q

CONTRACTS = {
    "find_max_subarray_sum": "Finds the maximum sum of a contiguous subarray within a list of integers.",
    "find_equilibrium_index": "Finds the equilibrium index of a list, where the sum of elements on the left is equal to the sum of elements on the right.",
    "calculate_median": "Calculates the median of a list of numbers.",
    "is_armstrong_number": "Checks if a number is an Armstrong number.",
    "binary_addition": "Adds two binary numbers and returns the result as a binary string.",
    "reverse_string": "Reverses the characters in a string.",
    "is_rotation": "Checks if one string is a rotation of another string.",
    "is_perfect_square": "Checks if a number is a perfect square.",
}


def decision(issue, description):
    _, _, name, _, actual, options = issue
    if name not in CONTRACTS or description != CONTRACTS[name]:
        return "inspect"
    if name == "find_equilibrium_index" and options == [-1] and actual == 0:
        return "inspect"
    return "hold"


def main(stage):
    root = Q / stage
    tool_math.main(stage)
    report = root / "tool-math-01.json"
    proof = load(report)
    for name, h in proof["hashes"].items():
        if file_hash(root / name) != h:
            raise ValueError("input drift")
    issues = {r["id"]: r["issues"] for r in rows(root / "tool-math-01.jsonl")}
    if len(issues) != proof["targets"]:
        raise ValueError("duplicate finding")
    if stage == "combined":
        tool_arithmetic.main()
        arithmetic = root / "arithmetic-01.json"
        extra = load(arithmetic)
        for name, h in extra["hashes"].items():
            if file_hash(root / name) != h:
                raise ValueError("arithmetic drift")
        added = set()
        for row in rows(root / "arithmetic-01.jsonl"):
            k = row["id"]
            if k in added or not row["issues"]:
                raise ValueError("invalid arithmetic finding")
            added.add(k)
            current = issues.setdefault(k, [])
            known = {tuple(x[:3]) for x in current}
            current.extend(x for x in row["issues"] if tuple(x[:3]) not in known)
        if len(added) != extra["targets"]:
            raise ValueError("arithmetic coverage")
    results = []
    counts = Counter()
    for r in rows(root / "selected.jsonl"):
        if r[4] not in issues:
            continue
        ms, tools = r[8:]
        descriptions = {
            t["function"]["name"]: t["function"].get("description") for t in tools
        }
        evidence = []
        for issue in issues.pop(r[4]):
            i, j, name = issue[:3]
            f = ms[i]["tool_calls"][j]["function"]
            status = decision(issue, descriptions[f["name"]])
            counts[name, status] += 1
            evidence.append([status, digest(issue), digest([ms[: i + j + 2], tools])])
        results.append(
            {
                "id": r[4],
                "status": "hold"
                if any(v[0] == "hold" for v in evidence)
                else "inspect",
                "evidence": evidence,
            }
        )
    if issues:
        raise ValueError("missing target")
    path = root / "tool-math-holds-01.jsonl"
    immutable_rows(path, results)
    receipt = {
        "training_ready": False,
        "report": file_hash(report),
        "holds": file_hash(path),
        "counts": Counter(r["status"] for r in results),
        "by_contract": [[*k, v] for k, v in sorted(counts.items())],
    }
    if stage == "combined":
        receipt["arithmetic"] = file_hash(arithmetic)
    immutable(root / "tool-math-holds-01.json", receipt)
    print(receipt["counts"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
