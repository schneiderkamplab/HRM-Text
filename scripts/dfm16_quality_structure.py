"""Contract-specific checks, independent of model verdicts."""

import json
import re
from collections import Counter

from scripts.dfm16_quality_exposure import OUT


def zebra(prompt, answer):
    schema = json.loads(prompt[prompt.rindex("\n{") + 1 :])
    result = json.loads(answer)
    if result.keys() != schema.keys():
        return False
    attributes = prompt.split("\n\n")[2].splitlines()
    for key, values in result.items():
        if (
            not isinstance(values, list)
            or len(values) != len(attributes)
            or len(values) != len(schema[key])
        ):
            return False
    for i, line in enumerate(attributes):
        options = re.split(", | og ", line.split(": ", 1)[1].removesuffix("."))
        if Counter(options) != Counter(values[i] for values in result.values()):
            return False
    return True


def check():
    stats = Counter()
    failures = []
    for path in (OUT / "packages").glob("*zebra*.jsonl"):
        with path.open() as f:
            for row in map(json.loads, f):
                prompt, answer = row["messages"]
                try:
                    valid = zebra(prompt["content"], answer["content"])
                except (ValueError, TypeError, IndexError, KeyError):
                    valid = None
                stats[path.stem + "/" + str(valid)] += 1
                if not valid:
                    failures.append(row["id"])
    with (OUT / "prefix-targets.jsonl").open() as f:
        for row in map(json.loads, f):
            answer = row["target"].removesuffix("<turn|>\n")
            if "Answer with the option number and its text." in row["history"]:
                valid = answer in row["history"].splitlines() and bool(
                    re.match(r"^\d+\. ", answer)
                )
                stats["option/" + str(valid)] += 1
                if not valid:
                    failures.append(row["row"])
            if row["source"] == "LocalLLaMA/typed-decisions":
                p = json.loads(answer)
                valid = (
                    all(0 <= v <= 1 for v in p.values())
                    and abs(sum(p.values()) - 1) < 1e-4
                )
                stats["probability/" + str(valid)] += 1
                if not valid:
                    failures.append(row["row"])
    (OUT / "structure.json").write_text(
        json.dumps({"stats": stats, "review": failures}, indent=2)
    )


if __name__ == "__main__":
    check()
