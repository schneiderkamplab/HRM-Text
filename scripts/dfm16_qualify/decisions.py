"""Conservative admission decisions, retaining original dissent and structural evidence."""

import gzip
import json
import re
from collections import Counter

import numpy as np

from scripts.dfm16_qualify.resolve import MODELS, Q, items
from scripts.dfm16_v5.audit import SYN
from scripts.dfm16_v5.patches import load, read


def math_reasons(prompt, answer):
    actual = re.findall(r"\\boxed\{(-?\d+)\}", answer)
    if not actual:
        return []
    flags = []
    supplied = re.findall(r"\\boxed\{(-?\d+)\}", prompt)
    if actual[-1] in supplied:
        flags.append("answer_in_prompt")
    elif supplied:
        flags.append("conflicting_box_example")
    if re.search(r"\\box(?!ed\{)|\\end\{box\}|\\boxed\{[^{}]*\}\\[}]?\s*$", prompt):
        flags.append("damaged_box")
    return flags


def main():
    known = {r["id"] for r in load("unresolved")}
    expected = {k for k, _, _ in items()}
    reviews = []
    counts = {}
    for model in MODELS[:2]:
        data = list(map(json.loads, (Q / (model + ".jsonl")).open()))
        votes = {r["id"]: r["decision"] for r in data}
        if (
            len(data) != len(expected)
            or set(votes) != expected
            or any(
                r["model"] != model or r["decision"] not in ["accept", "reject"]
                for r in data
            )
        ):
            raise ValueError(model)
        counts[model] = dict(Counter(r["expected"] + "_" + r["decision"] for r in data))
        reviews.append(votes)
    reasons = {}
    for k in known:
        n = sum(v[k] == "reject" for v in reviews)
        reasons[k] = [["uncertified_reversal"], ["split"], ["confirmed_risk"]][n]
    n = 0
    for p in sorted(SYN.glob("*.math-code.json")):
        with gzip.open(json.loads(p.read_text())["train"]) as stream:
            for r in map(json.loads, stream):
                n += 1
                issues = math_reasons(
                    r["messages"][0]["content"], r["messages"][-1]["content"]
                )
                if issues:
                    reasons.setdefault(r["id"], []).extend(issues)
    if n != 75000:
        raise ValueError(n)
    policy = np.load(Q.parent / "v5/policy.npy", "r")
    removed = Counter()
    with (Q / "decisions.jsonl").open("w") as f:
        for r in read("conversation-map"):
            k = r["id"]
            if k not in reasons:
                continue
            was_live = not int(policy[r["start"]])
            if k in known and not was_live:
                raise ValueError(k)
            if was_live:
                removed.update(reasons[k])
                removed["total"] += 1
            print(
                json.dumps(
                    dict(
                        **r,
                        was_live=was_live,
                        exclude=True,
                        reasons=reasons.pop(k),
                        votes=[v.get(k) for v in reviews],
                    )
                ),
                file=f,
            )
    if reasons:
        raise ValueError("missing IDs")
    counts["new_exclusions"] = removed
    (Q / "decisions.json").write_text(json.dumps(counts, indent=2))
    print(counts)


if __name__ == "__main__":
    main()
