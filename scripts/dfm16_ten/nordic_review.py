"""Independently identify candidate languages and have both judges check contextual legitimacy."""

import asyncio
import json
import re
from collections import Counter

from lingua import Language as L
from lingua import LanguageDetectorBuilder

from dfm12.io import rows
from scripts.dfm16_ten.judge import ROOT, immutable_rows, review
from scripts.dfm16_ten.nordic import PROMPT


def main():
    detector = LanguageDetectorBuilder.from_languages(
        L.DANISH,
        L.BOKMAL,
        L.NYNORSK,
        L.SWEDISH,
        L.ENGLISH,
        L.GERMAN,
        L.ICELANDIC,
        L.FRENCH,
        L.SPANISH,
    ).build()
    data = []
    for p in rows(ROOT / "nordic.jsonl"):
        a = p["answer"]
        t = a if len(a) > 110 else p["prompt"].partition("\n\n")[2] + " " + a
        x = detector.compute_language_confidence_values(t)[0]
        if (
            x.value < 0.9
            or p["side"] == "no"
            and x.language in (L.BOKMAL, L.NYNORSK)
            or p["side"] == "is"
            and x.language == L.ICELANDIC
        ):
            continue
        if (
            p["side"] == "fo"
            and len(
                set(
                    re.findall(
                        r"\b(?:tað|hevur|við|eisini|fyri|ikki|verður|hava|tá|sum|av|ella|til|hjá|úr|eru)\b",
                        t.lower(),
                    )
                )
            )
            >= 5
        ):
            continue
        data.append({**p, "detected": x.language.name})
    folder = ROOT / "check-nordic"
    folder.mkdir(exist_ok=True)
    immutable_rows(folder / "input.jsonl", data)
    print(Counter((p["side"], p["detected"]) for p in data), flush=True)
    items = [
        (
            p["id"],
            None,
            json.dumps(
                {k: p[k] for k in ("side", "prompt", "answer")}, ensure_ascii=False
            ),
        )
        for p in data
    ]
    votes = asyncio.run(review(folder, items, PROMPT))
    bad = [p for p in data if votes[p["id"]] == ["reject"] * 2]
    immutable_rows(folder / "flagged.jsonl", bad)
    print(Counter((p["side"], p["detected"]) for p in bad))


if __name__ == "__main__":
    main()
