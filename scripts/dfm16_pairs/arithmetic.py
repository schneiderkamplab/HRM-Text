"""Recompute numeric references using a restricted exact rational expression parser."""

import ast
import gzip
import json
import operator
from collections import Counter
from fractions import Fraction

from scripts.dfm16_pairs.synthetic import ROOT, SYN

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def compute(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return Fraction(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -compute(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](compute(node.left), compute(node.right))
    raise ValueError(ast.dump(node))


def main():
    report = {}
    for path in sorted(SYN.glob("*.math-code.json")):
        meta = json.loads(path.read_text())
        stats = Counter()
        with gzip.open(meta["metadata"]) as f:
            for r in map(json.loads, f):
                ref = r["provenance"].get("reference") or {}
                if type(ref.get("answer")) is not int:
                    continue
                if (
                    compute(ast.parse(ref["expression"], mode="eval").body)
                    != ref["answer"]
                ):
                    raise ValueError(r["id"])
                stats["verified"] += 1
        report[path.stem] = stats
    print(report)
    (ROOT / "arithmetic.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
