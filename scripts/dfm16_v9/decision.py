"""Both models must accept a unique assignment and reject each counterfactual."""

import json
from collections import defaultdict

from scripts.dfm16_v9.anchored import anchored
from scripts.dfm16_v9.judge import MODELS, Q, controls, reviews
from scripts.dfm16_v9.repeated import repeated


def accepted(d, kind):
    return all(
        d[m, k] == ("accept" if k == kind else "reject")
        for m in MODELS
        for k in ("direct", "swap", "ambiguous")
    )


def assess(name, items):
    valid = {(tuple(s), m, t): h for (s, m, t, h), req in reviews(items)}
    d = defaultdict(dict)
    for s, m, t, h, v in map(json.loads, (Q / f"{name}.jsonl").open()):
        if valid.get((tuple(s), m, t)) != h or (m, t) in d[tuple(s)]:
            raise ValueError((name, s))
        d[tuple(s)][m, t] = v
    if len(d) != len(items) or any(len(row) != 6 for row in d.values()):
        raise ValueError("incomplete")
    return d


def decide():
    counts = {}
    for name, items in [
        ("control", list(controls())),
        ("repeated", list(repeated())),
        ("anchored", list(anchored())),
        ("pilot", list(map(json.loads, (Q / "candidates.jsonl").open()))),
    ]:
        data = assess(name, items)
        stats = {
            "rows": len(data),
            "direct": sum(accepted(r, "direct") for r in data.values()),
            "wrong": sum(accepted(r, "swap") for r in data.values()),
            "ambiguous": sum(
                all(r[m, "ambiguous"] == "accept" for m in MODELS)
                for r in data.values()
            ),
        }
        print(name, stats, flush=True)
        counts[name] = stats
        if name != "pilot" and (stats["wrong"] or stats["ambiguous"]):
            raise ValueError("unsafe consensus")
    if counts["anchored"]["rows"] < 300 or counts["anchored"]["direct"] < 240:
        raise ValueError("insufficient matched controls")
    (Q / "calibration.json").write_text(json.dumps(counts, indent=2))
    return [(s, f, y) for s, f, y in items if accepted(data[tuple(s)], "direct")]


if __name__ == "__main__":
    from scripts.dfm16_v9.judge import writable

    writable()
    decide()
