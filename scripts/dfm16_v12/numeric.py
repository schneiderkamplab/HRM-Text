"""Conservative numeric evidence checks for assistant prose."""

import json
import re
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal, DecimalException, localcontext

from scripts.dfm16_v12.pool import Q, parent, rows

NUM = r"(?<!\w)[+−-]?\d+(?:[.,]\d+)*"
NUMBER = re.compile(NUM)
EQUATION = re.compile(
    rf"({NUM})[ \t]*([+×*/−-])[ \t]*({NUM})[ \t]*=[ \t]*({NUM})(?![\d.,]\d)"
)
LIST = re.compile(r"(?m)^[ \t]*(?:\*\*)?(\d{1,2})[.)][ \t]+")


def value(raw, icelandic=False):
    raw = raw.replace("−", "-")
    if icelandic:
        raw = raw.translate(str.maketrans(".,", ",."))
    if "," in raw:
        if not re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", raw):
            raise ValueError("format")
        raw = raw.replace(",", "")
    return Decimal(raw)


def classify(ms, icelandic=False):
    known = set()
    evidence = []
    binary = set()
    for j, m in enumerate(ms):
        text = m.get("content") or ""
        if m["role"] in ("tool", "user"):
            for raw in NUMBER.findall(text):
                try:
                    known.add(value(raw, icelandic and m["role"] == "user"))
                except (ValueError, DecimalException):
                    pass
            continue
        for call in m.get("tool_calls") or []:
            f = call["function"]
            if f["name"].split(".")[-1] == "binary_addition" and isinstance(
                f["arguments"], dict
            ):
                binary.add(
                    tuple(
                        str(f["arguments"].get(k)).lstrip("0") or "0"
                        for k in ("a", "b")
                    )
                )
        if m["role"] != "assistant" or not text:
            continue
        markers = list(LIST.finditer(text))
        skip = (
            {x.start(1) for x in markers}
            if len(markers) > 1
            and [int(x[1]) for x in markers] == list(range(1, len(markers) + 1))
            else set()
        )
        verified = set()
        try:
            for eq in EQUATION.finditer(text):
                a, op, b, result = eq.groups()
                if (
                    text[: eq.start()]
                    .rstrip(" \t")
                    .endswith(("+", "*", "/", "×", "−", "^"))
                ):
                    continue
                if (
                    op == "+"
                    and (a.lstrip("0") or "0", b.lstrip("0") or "0") in binary
                    and all(re.fullmatch("[01]+", v) for v in (a, b, result))
                ):
                    if int(a, 2) + int(b, 2) != int(result, 2):
                        return "wrong_equation", [[j, eq.group()]]
                    verified.add(eq.start(4))
                    continue
                x, y, z = [value(v, icelandic) for v in (a, b, result)]
                if x not in known or y not in known:
                    continue
                with localcontext() as ctx:
                    ctx.prec = 80
                    if op in ("−", "-"):
                        correct = x - y == z
                    elif op == "+":
                        correct = x + y == z
                    elif op == "/":
                        correct = y != 0 and x == y * z
                    else:
                        correct = x * y == z
                if not correct:
                    return "wrong_equation", [[j, eq.group()]]
                verified.add(eq.start(4))
            for match in NUMBER.finditer(text):
                raw = match.group()
                if match.start() in skip:
                    kind = "list"
                elif match.start() in verified:
                    kind = "equation"
                else:
                    v = value(raw, icelandic)
                    if v in known:
                        continue
                    if (
                        re.match(r"\s*%", text[match.end() :])
                        and v / 100 in known
                        and abs(v) <= 100
                    ):
                        kind = "percent"
                    elif (
                        not re.match(r"\s*%", text[match.end() :])
                        and -6 <= v.as_tuple().exponent <= -2
                        and any(
                            x.as_tuple().exponent < v.as_tuple().exponent
                            and abs(x - v) < 1
                            and x.quantize(v, rounding=ROUND_HALF_UP) == v
                            for x in known
                        )
                    ):
                        kind = "rounded"
                    else:
                        return "unverified", [[j, raw]]
                evidence.append([j, raw, kind])
        except (ValueError, DecimalException):
            return "format", [[j, "parse"]]
    return "supported", evidence


def check(r):
    return classify(r[8], r[0] not in (5532, 5533))


if __name__ == "__main__":
    counts = Counter()
    with (Q / "numbers.jsonl").open("w") as out:
        for r in rows(parent / "bindings.jsonl"):
            status, proof = check(r)
            counts[status] += 1
            print(json.dumps([r[4], status, proof]), file=out)
    print(counts)
