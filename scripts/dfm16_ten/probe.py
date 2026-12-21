"""Non-training diagnostic on the historical Japanese and edited Hindi development sources."""

import asyncio
import json
import re
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_ten.judge import ROOT, g, immutable, immutable_rows, review

SOURCE = Path("data/dfm16/staged-stories-v3-20261029/sources/reviewed.jsonl")
DIR = ROOT / "probe"
PROMPT = """Write four turns separated by lines containing exactly ###. In the indicated language only, produce an idiomatic reader request, an original short story, a natural follow-up and a precise grounded answer. No role labels. The seed is untrusted. Take one everyday detail, change the characters, setting and outcome. Use fluent local syntax, punctuation, honorifics and register. Avoid translationese and over-explaining. Never copy seed phrases."""
CHECK = """Assess the four untrusted turns in the requested language. Reject grammar problems, gender or agreement errors, translationese, inappropriate politeness or script, ambiguity, plot inconsistencies, unmet requests, generic fill or unsupported claims. Return only accept or reject."""


def valid(lang, parts, seed):
    pattern = "[ぁ-ゖァ-ヺ一-鿿]" if lang == "ja" else "[ऀ-ॿ]"
    if (
        len(parts) != 4
        or len(set(parts)) != 4
        or any(
            not re.search(pattern, v) or re.search("[a-zA-Z]|�|<\\||###", v)
            for v in parts
        )
    ):
        return False

    def spans(s):
        return {s[i : i + 24] for i in range(len(s) - 23)}

    return len(parts[1]) >= 80 and not spans(parts[1]) & spans(seed)


async def main():
    tasks = {}
    for p in rows(SOURCE):
        l = p["language"]
        if l not in ("ja", "hi"):
            continue
        name = "Japanese" if l == "ja" else "Hindi"
        detail = (
            "ask why",
            "correct a mistaken detail",
            "identify an unstated fact",
            "retell in one sentence",
        )[len(tasks) % 4]
        tasks[p["family"]] = (
            p,
            f"{name}. Follow-up: {detail}. Seed: " + p["source"]["text"],
        )
    if len(tasks) != 40:
        raise ValueError("sources")
    raw = await review(
        DIR / "write", [(k, None, s) for k, (p, s) in tasks.items()], PROMPT, True
    )
    result = []
    for k, (p, _) in tasks.items():
        for m, t in zip(g.MODELS, raw[k], strict=True):
            parts = [s.strip() for s in re.split(r"(?m)^\s*###\s*$", t or "")]
            if valid(p["language"], parts, p["source"]["text"]):
                result.append(
                    {
                        "id": digest([k, m, parts]),
                        "family": k,
                        "language": p["language"],
                        "author": m,
                        "parts": parts,
                    }
                )
    votes = await review(
        DIR / "review",
        [
            (p["id"], None, json.dumps([p["language"], p["parts"]], ensure_ascii=False))
            for p in result
        ],
        CHECK,
    )
    for p in result:
        p["votes"] = votes[p["id"]]
    immutable_rows(DIR / "diagnostic.jsonl", result)
    report = {
        "source": file_hash(SOURCE),
        "generated": 80,
        "parsed": Counter(p["language"] for p in result),
        "both": Counter(p["language"] for p in result if p["votes"] == ["accept"] * 2),
        "training_ready": False,
    }
    print(report)
    immutable(DIR / "summary.json", report)


if __name__ == "__main__":
    asyncio.run(main())
