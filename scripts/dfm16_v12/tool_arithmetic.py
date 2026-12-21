"""Additional contract-specific checks on numeric histories, separate from trial 01."""

import json
import math
import statistics
from collections import Counter

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q

CONTRACTS = {
    "average": "Calculates the arithmetic mean of a list of numbers.",
    "cagr": "Calculates the Compound Annual Growth Rate (CAGR) of an investment.",
    "calculate_angle": "Calculates the angle between the hour and minute hands of "
    "a clock.",
    "calculate_grade": "Calculates the weighted average grade based on scores and "
    "their corresponding weights.",
    "calculate_median": "Calculates the median of a list of numbers.",
    "calculate_standard_deviation": "Calculates the standard deviation of a list "
    "of numbers.",
    "circle_area": "Computes the area of a circle given its radius.",
    "compound_interest": "Calculates the compound interest of an investment.",
    "count_bits": "Counts the number of set bits (1's) in the binary "
    "representation of a number.",
    "density": "Calculates the density of an object given its mass and volume.",
    "displacement": "Calculates the displacement of an object given its initial "
    "velocity, acceleration, and time.",
    "final_velocity": "Calculates the final velocity of an object given its "
    "initial velocity, acceleration, and time.",
    "greatest_common_divisor": "Computes the greatest common divisor (GCD) of two "
    "non-negative integers.",
    "is_power": "Checks if a number is a power of a given base.",
    "is_power_of_two": "Checks if a number is a power of two.",
    "is_sum_of_cubes": "Checks if a number is the sum of the cubes of its digits.",
    "least_common_multiple": "Computes the least common multiple (LCM) of two "
    "positive integers.",
    "permutation_count": "Calculates the number of permutations of k elements "
    "from a set of n elements.",
    "sort_numbers": "Sorts a list of numbers in ascending or descending order.",
    "std_deviation": "Calculates the standard deviation of a list of numbers.",
    "triangle_area": "Computes the area of a triangle given its base and height.",
}


def numeric(x):
    return type(x) in (float, int) and abs(x) <= 1e15


def expected(name, a):
    if name not in CONTRACTS:
        return []
    if name in (
        "average",
        "calculate_median",
        "std_deviation",
        "calculate_standard_deviation",
        "sort_numbers",
    ):
        v = a.get("numbers")
        if not isinstance(v, list) or not v or not all(map(numeric, v)):
            return []
        if name == "average":
            return [statistics.mean(v)]
        if name == "calculate_median":
            return [statistics.median(v)]
        if name == "sort_numbers":
            return (
                [sorted(v, reverse=a["descending"])]
                if type(a.get("descending")) is bool
                else []
            )
        return [statistics.pstdev(v), statistics.stdev(v)] if len(v) > 1 else []
    if name == "calculate_grade":
        v, w = a.get("scores"), a.get("weights")
        if (
            isinstance(v, list)
            and isinstance(w, list)
            and len(v) == len(w)
            and all(map(numeric, v + w))
            and sum(w) in (1, 100)
        ):
            return [sum(x * y for x, y in zip(v, w, strict=True)) / sum(w)]
        return []
    if not all(map(numeric, a.values())):
        return []
    if name == "calculate_angle":
        h, m = a["hour"], a["minute"]
        if 0 <= h < 24 and 0 <= m < 60:
            delta = abs(30 * (h % 12) - 5.5 * m)
            return [delta, 360 - delta]
    if name == "triangle_area":
        return [a["base"] * a["height"] / 2]
    if name == "circle_area":
        return [math.pi * a["radius"] ** 2]
    if name == "density" and a["volume"] > 0:
        return [a["mass"] / a["volume"]]
    if name in ("displacement", "final_velocity"):
        v, g, t = a["initial_velocity"], a["acceleration"], a["time"]
        return [v + g * t if name == "final_velocity" else v * t + g * t * t / 2]
    if name == "compound_interest":
        p, r, t, n = a["principal"], a["rate"], a["time"], a["n"]
        if p > 0 and 0 < r < 1 and 0 < t <= 100 and 1 <= n <= 365:
            end = p * (1 + r / n) ** (n * t)
            return [end, end - p]
    if name == "cagr":
        x, y, t = a["start_value"], a["end_value"], a["years"]
        if min(x, y) > 0 and 1 <= t <= 100:
            rate = (y / x) ** (1 / t) - 1
            return [rate, rate * 100]
    if any(type(x) is not int or x < 0 for x in a.values()):
        return []
    if name == "permutation_count" and a["k"] <= a["n"] <= 100:
        return [math.perm(a["n"], a["k"])]
    if name == "greatest_common_divisor":
        return [math.gcd(a["a"], a["b"])]
    if name == "least_common_multiple":
        return [math.lcm(a["a"], a["b"])]
    if name == "count_bits":
        return [a["num"].bit_count()]
    if name == "is_sum_of_cubes":
        return [a["num"] == sum(int(c) ** 3 for c in str(a["num"]))]
    if name in ("is_power", "is_power_of_two"):
        x, b = a["num"], 2 if name == "is_power_of_two" else a["base"]
        if b > 1 and x > 1:
            while x % b == 0:
                x //= b
            return [x == 1]
    return []


def inspect(ms, tools, checked):
    descriptions = {
        t["function"]["name"]: t["function"].get("description") for t in tools
    }
    for i, m in enumerate(ms[:-1]):
        for j, c in enumerate(m.get("tool_calls") or []):
            f = c["function"]
            name = f["name"].split(".")[-1]
            if name not in CONTRACTS or descriptions.get(f["name"]) != CONTRACTS[name]:
                continue
            reply = ms[i + j + 1]
            if reply["role"] != "tool" or (
                reply.get("tool_call_id") and reply["tool_call_id"] != c.get("id")
            ):
                raise ValueError("tool order")
            try:
                options = expected(name, f["arguments"])
                actual = json.loads(reply["content"])
            except (ValueError, TypeError, KeyError, OverflowError):
                continue
            while isinstance(actual, dict) and len(actual) == 1:
                actual = next(iter(actual.values()))
            if not options:
                continue
            if type(options[0]) is bool or isinstance(options[0], list):
                if type(actual) != type(options[0]):
                    continue
                valid = actual in options
            elif numeric(actual) and all(math.isfinite(x) for x in options):
                valid = any(
                    math.isclose(actual, x, rel_tol=1e-6, abs_tol=0.005001)
                    for x in options
                )
            else:
                continue
            checked[name] += 1
            if not valid:
                yield [i, j, name, f["arguments"], actual, options]


def main():
    root = Q / "combined"
    screen = root / "argument-screen.jsonl"
    selected = root / "selected.jsonl"
    if (
        file_hash(screen) != load(root / "argument-screen.json")["proposal_sha256"]
        or file_hash(selected)
        != load(root / "argument-exposure.json")["hashes"][selected.name]
    ):
        raise ValueError("inputs")
    keep = {p["id"] for p in rows(screen)}
    checked = Counter()
    findings = []
    for r in rows(selected):
        if r[4] in keep:
            keep.remove(r[4])
            issues = list(inspect(r[8], r[9], checked))
            if issues:
                findings.append({"id": r[4], "issues": issues})
    if keep or not checked:
        raise ValueError("coverage")
    path = root / "arithmetic-01.jsonl"
    immutable_rows(path, findings)
    flags = Counter(x[2] for r in findings for x in r["issues"])
    immutable(
        root / "arithmetic-01.json",
        {
            "training_ready": False,
            "targets": len(findings),
            "checked": checked,
            "flags": flags,
            "hashes": {f.name: file_hash(f) for f in (screen, selected, path)},
        },
    )
    print(sum(checked.values()), len(findings), flags)


if __name__ == "__main__":
    main()
