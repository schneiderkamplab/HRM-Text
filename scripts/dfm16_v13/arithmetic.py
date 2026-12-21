"""Triage isolated numeric equalities in existing diagnostic draws, never auto-drop."""

import re
from collections import Counter
from decimal import Decimal, localcontext

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13.experiment import BASE, MODELS, ROOT

SOURCE = BASE.parent / "residual-01"
OUT = ROOT.parent / "inherited-01"
NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
EQ = re.compile(rf"({NUM})\s*(\\times|\\cdot|×|\+|-|\*)\s*({NUM})\s*=\s*({NUM})")


def errors(text, lang):
    with localcontext() as ctx:
        ctx.prec = 120
        for line in text.splitlines():
            m = EQ.fullmatch(
                line.strip(" \t$").removeprefix("\\[").removesuffix("\\]").strip()
            )
            if not m or len(line) > 110 or (lang == "silo" and "," in line):
                continue
            a, b, c = [Decimal(m[i].replace(",", "")) for i in (1, 3, 4)]
            expected = a + b if m[2] == "+" else a - b if m[2] == "-" else a * b
            if abs(expected - c) > Decimal(1).scaleb(c.as_tuple().exponent) / 2:
                yield {"line": line, "expected": str(expected)}


def main():
    OUT.mkdir(exist_ok=True)
    exclusions = SOURCE / "exclusions-4b39d41fb06e8782.json"
    dropped = set(load(exclusions)["epochs"][0]["indices"])
    pins = {exclusions.name: file_hash(exclusions)}
    counts = Counter()
    findings = []

    def packets(name):
        path = SOURCE / f"{name}.jsonl"
        pins[path.name] = file_hash(path)
        return rows(path)

    for source in ("ultra", "silo"):
        votes = [
            {r["id"]: r["decision"] for r in packets(f"{source}-{m}")} for m in MODELS
        ]
        for p in packets(source):
            k = p["id"]
            if not k.startswith("v11/0/"):
                raise ValueError(k)
            if int(k.split("/")[-1]) in dropped:
                continue
            counts[source] += 1
            issues = list(errors(p["response"], source))
            if issues:
                findings.append(
                    {
                        "source": source,
                        "id": k,
                        "issues": issues,
                        "votes": [v[k] for v in votes],
                    }
                )
    immutable_rows(OUT / "suspects.jsonl", findings)
    report = {
        "training_ready": False,
        "inputs": pins,
        "scanned": counts,
        "rows": len(findings),
        "dual_accept": sum(f["votes"] == ["accept"] * 2 for f in findings),
    }
    print(counts, len(findings), report["dual_accept"])
    immutable(OUT / "summary.json", report)


if __name__ == "__main__":
    main()
