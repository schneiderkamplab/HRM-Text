"""Screening signals only. Never change admission based on these alone."""

import json
import re
from collections import Counter
from hashlib import sha256

from scripts.dfm16_quality_exposure import OUT
from scripts.dfm16_quality_faroese import packets


def flags(messages):
    if not messages or messages[-1]["role"] != "assistant":
        yield "check_final_role"
    for m in messages:
        text = m.get("content") or ""
        role = m["role"]
        if "\ufffd" in text:
            yield role + "_replacement"
        if re.search("[\ue000-\uf8ff]", text):
            yield role + "_private_use"
        if re.search(r"(?:<start_of_turn>|<end_of_turn>|<\|im_start\|>)", text):
            yield role + "_template"
        if text.count("```") % 2:
            yield role + "_code_fence"
        if re.search(r"(.{40,160})\1\1", text, re.DOTALL):
            yield role + "_repeated"


def scan():
    counts = Counter()
    seen = {}
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / "fo-signals.jsonl").open("w") as f:
        for r in packets(full=True):
            task = r["task"]
            counts[task + "/total"] += 1
            issues = set(flags(r["messages"]))
            key = sha256(
                json.dumps([r["messages"], r["tools"]], sort_keys=True).encode()
            ).digest()
            first = seen.setdefault(key, r["id"])
            if first != r["id"]:
                issues.add("duplicate")
            if issues:
                counts.update(task + "/" + issue for issue in issues)
                print(
                    json.dumps(
                        {
                            "id": r["id"],
                            "task": task,
                            "index": r["index"],
                            "flags": sorted(issues),
                            "first": first,
                        }
                    ),
                    file=f,
                )
    (OUT / "fo-counts.json").write_text(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == "__main__":
    scan()
