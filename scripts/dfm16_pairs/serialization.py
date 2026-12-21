"""Find exposed generator fields in prose before a Python block. Never run dataset code."""

import ast
import gzip
import json
import re
from collections import Counter

from scripts.dfm16_pairs.synthetic import ROOT, SYN


def issues(content):
    result = []
    blocks = re.findall(r"^```python\s*\n(.*?)^```", content, re.MULTILINE | re.DOTALL)
    prose = content.split("```python")[0]
    if blocks and re.search(
        r'"\s*,\s*"(?:code|reasoning|instruction|response|prompt|answer|solution|user|assistant)"\s*:\s*"',
        prose,
    ):
        result.append("serialized_field")
    for block in blocks:
        try:
            ast.parse(block)
        except (ValueError, SyntaxError):
            result.append("syntax")
    return result


def main():
    stats = Counter()
    with (ROOT / "serialization.jsonl").open("w") as f:
        for path in sorted(SYN.glob("*.math-code.json")):
            with gzip.open(json.loads(path.read_text())["train"]) as data:
                for r in map(json.loads, data):
                    stats["total"] += 1
                    msg = r["messages"][-1]["content"]
                    errors = issues(msg)
                    if errors:
                        stats.update(errors)
                        print(
                            json.dumps(
                                {
                                    "id": r["id"],
                                    "language": path.stem,
                                    "issues": errors,
                                    "excerpt": msg[-440:],
                                },
                                ensure_ascii=False,
                            ),
                            file=f,
                        )
    print(stats)


if __name__ == "__main__":
    main()
