"""One real draw per represented base range. Diagnostic findings only."""

import re
from collections import Counter

from dfm12.io import digest, rows
from scripts.dfm16_scale.backing import OUT, TOKENIZER, T, Tokenizer, array
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13.expansion import equations


def text():
    tok = Tokenizer.from_file(str(TOKENIZER))
    base, suffix = (array(T, "tokens." + k) for k in ("base", "suffix"))

    def decode(a, b):
        data = base
        if a >= len(base):
            a -= len(base)
            data = suffix
        if a < 0 or b < 1 or a + b > len(data):
            raise ValueError("span")
        return tok.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    return decode


def main():
    decode = text()
    data, ends = sources()
    fields = arrays(0)
    counts = Counter()
    stages = Counter()
    findings = []
    covered = set()
    for r in rows(OUT / "sentinels.jsonl"):
        a, b, x, y = r["coord"]
        j = r["range"]
        if [v[r["row"]] for v in fields] != r["coord"] or ends.searchsorted(
            x, side="right"
        ) != j:
            raise ValueError("rank")
        p = decode(a, b)
        s = decode(x, y)
        owner = data[j] if j < len(data) else {"stage": "suffix", "source": "mixed"}
        stages[owner["stage"]] += 1
        covered.add((owner["stage"], owner["source"]))
        body = s.rpartition("<channel|>")[2].removesuffix("<turn|>\n").strip()
        flags = []
        if "�" in s:
            flags.append("encoding")
        if not body:
            flags.append("empty")
        if re.search(r"(?i)as an ai (language )?model|som (en )?(ai|sprogmodel)", body):
            flags.append("assistant boilerplate")
        if re.search(
            r"(?i)\b(?:insert (?:name|answer|text) here|lorem ipsum|your answer here)\b",
            body,
        ):
            flags.append("placeholder")
        if re.search(
            r"(?i)\b(?:translation|oversættelse|translate|oversæt)\b", p[-1600:]
        ):
            orig = set(re.findall(r"\b(?:18|19|20)\d\d\b", p))
            novel = set(re.findall(r"\b(?:18|19|20)\d\d\b", body)) - orig
            if novel:
                flags.append("year")
        if re.search(r"\d\s*=", body) and len(body) < 12000:
            _, issues = equations.inspect(body, False, lambda p=p: p)
            if issues:
                flags.append("arithmetic")
        if flags:
            counts.update(flags)
            findings.append(
                {
                    **r,
                    "flags": flags,
                    "stage": owner["stage"],
                    "source": owner["source"],
                    "sha": digest([p, s]),
                    "question": p[-1100:],
                    "response": s[-1100:],
                }
            )
    immutable_rows(OUT / "sentinel-flags.jsonl", findings)
    report = {
        "stages": stages,
        "covered_base_sources": len(covered - {("suffix", "mixed")}),
        "flags": counts,
        "unique": len(findings),
    }
    immutable(OUT / "sentinel.json", report)
    print(report)


if __name__ == "__main__":
    main()
