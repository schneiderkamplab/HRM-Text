"""Conservative numeric triage. No evaluation of source code or automatic exclusions."""

import re
from decimal import Decimal, localcontext

NUM = r"[+-]?\d{1,15}(?:[.,]\d{1,12})?"
UNIT = r"(?:mm|cm|km|m|mg|kg|g|ml|cl|dl|l|min|h|s)"
EXPR = re.compile(
    rf"({NUM})\s*(%|{UNIT})?\s*(?:(\+|-|/|×|÷|·|\*|of|luvusta|\\times|\\cdot|\\div)\s*({NUM}))?\s*=\s*({NUM})\s*({UNIT})?[.]?"
)
SCALE = {
    u: (i, Decimal(f))
    for i, d in enumerate(
        (
            {"mm": 1, "cm": 10, "m": 1000, "km": 1000000},
            {"mg": 1, "g": 1000, "kg": 1000000},
            {"ml": 1, "cl": 10, "dl": 100, "l": 1000},
            {"s": 1, "min": 60, "h": 3600},
        )
    )
    for u, f in d.items()
}
FINAL = re.compile(
    rf"(?:Final Answer|Answer|Vastaus|Lopputulos)\s*:\s*({NUM})[.]?", re.IGNORECASE
)
ASK = re.compile(
    rf"(?:(?:What is|Calculate|Laske|Paljonko on)\s+)?({NUM}\s*%?\s*(?:\+|-|/|×|÷|·|\*|of|luvusta|\\times|\\cdot|\\div)\s*{NUM})\s*[?=]?",
    re.IGNORECASE,
)
BOX = re.compile(r"\\boxed\{([^{}]+)\}")


def number(s, fi):
    if "," in s and (not fi or len(s.split(",")[1]) == 3):
        return None
    return Decimal(s.replace(",", "."))


def check(line, fi):
    m = EXPR.fullmatch(line)
    if not m:
        return
    left, u, op, right, result, v = m.groups()
    a, b, c = (number(s, fi) for s in (left, right or "0", result))
    if None in (a, b, c):
        return
    with localcontext() as ctx:
        ctx.prec = 70
        if (
            u == "%"
            and op in ("of", "luvusta", "×", "*", "·", r"\times", r"\cdot")
            and not v
        ):
            kind = "percentage"
            expected = a * b / 100
        elif u in SCALE and v in SCALE and not op and SCALE[u][0] == SCALE[v][0]:
            kind = "units"
            expected = a * SCALE[u][1] / SCALE[v][1]
        elif not u and not v and op and op not in ("of", "luvusta"):
            kind = "arithmetic"
            if op in ("/", "÷", r"\div"):
                if not b:
                    return
                expected = a / b
            elif op == "+":
                expected = a + b
            elif op == "-":
                expected = a - b
            else:
                expected = a * b
        else:
            return
        return (
            kind,
            expected,
            abs(expected - c) > Decimal(1).scaleb(c.as_tuple().exponent) / 2,
        )


def clean(line):
    return BOX.sub(
        r"\1",
        line.strip(" \t*$")
        .removeprefix(r"\[")
        .removesuffix(r"\]")
        .strip()
        .replace(r"\%", "%")
        .replace("−", "-")
        .replace("**", "")
        .replace("$", ""),
    )


def inspect(response, fi, question):
    counts = {}
    hits = []
    reasoning, _, visible = response.rpartition("<channel|>")
    for channel, text in (
        ("thought", reasoning),
        ("answer", visible.removesuffix("<turn|>\n")),
    ):
        if not text:
            continue
        for line in text.splitlines():
            if "=" not in line or len(line) > 130:
                continue
            r = check(clean(line), fi)
            if r:
                kind, expected, bad = r
                key = channel + "." + kind
                counts[key] = counts.get(key, 0) + 1
                if bad:
                    hits.append([key, line, str(expected)])
    last = visible.removesuffix("<turn|>\n").strip().rsplit("\n", 1)[-1]
    if len(last) < 120:
        raw = clean(last)
        match = FINAL.fullmatch(raw)
        value = match[1] if match else raw
        if re.fullmatch(NUM, value):
            q = question()
            if q.count("<|turn>user") == 1:
                request = q.split("<|turn>user")[-1].split("<turn|>")[0]
                expr = ASK.fullmatch(clean(request)) if len(request) < 140 else None
                if expr:
                    r = check(expr[1].lower() + "=" + value, fi)
                    if r:
                        counts["answer.final"] = 1
                        if r[2]:
                            hits.append(
                                ["answer.final", expr[1] + "=" + value, str(r[1])]
                            )
    return counts, hits
