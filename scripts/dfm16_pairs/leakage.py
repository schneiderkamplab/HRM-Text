"""Detect a missing required argument disclosed by an assistant before clarification."""

import gzip
import json
import re
from collections import Counter

from scripts.dfm16_pairs.synthetic import ROOT, SYN


def leaked(messages, scenario):
    field = scenario.get("missing_field")
    if not field:
        return None
    value = str(scenario["arguments"][field])
    if len(value) < 4 or not any(c.isdigit() for c in value):
        return None
    key = re.compile(r"(?<!\w)" + re.escape(value) + r"(?!\w)")
    for turn in messages:
        if turn["role"] == "tool" or turn.get("tool_calls"):
            break
        if key.search(turn["content"]):
            if turn["role"] == "assistant":
                return field, value
            break
    return None


def main():
    stats = Counter()
    with (ROOT / "premature.jsonl").open("w") as f:
        for path in sorted(SYN.glob("*.tool-dialogue.json")):
            meta = json.loads(path.read_text())
            with (
                gzip.open(meta["train"]) as data,
                gzip.open(meta["metadata"]) as evidence,
            ):
                for a, b in zip(data, evidence, strict=True):
                    r, e = json.loads(a), json.loads(b)
                    if r["id"] != e["id"]:
                        raise ValueError(r["id"])
                    scenario = e["provenance"].get("scenario") or {
                        "arguments": e["provenance"],
                        "missing_field": "warehouse"
                        if "warehouse" in e["provenance"]
                        and len(r["messages"]) > 2
                        and r["messages"][2]["role"] == "user"
                        else None,
                    }
                    stats["total"] += 1
                    if scenario.get("missing_field"):
                        stats["clarification"] += 1
                    bad = leaked(r["messages"], scenario)
                    if bad:
                        stats[path.stem] += 1
                        print(
                            json.dumps(
                                {
                                    "id": r["id"],
                                    "field": bad[0],
                                    "value": bad[1],
                                    "language": path.name.split(".")[0],
                                    "messages": r["messages"][:2],
                                },
                                ensure_ascii=False,
                            ),
                            file=f,
                        )
    print(stats)


if __name__ == "__main__":
    main()
