"""Flag shared details for inspection, excluding words supplied by the request."""

import re
from collections import Counter
from itertools import product

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_voice import MODELS, ROOT, requests


def shared(left, right, prompt):
    supplied = set(words(prompt))

    def capitals(text):
        return {
            w.casefold()
            for w in re.findall(r"[^\W\d_]+", text)
            if len(w) > 2 and w.istitle()
        } - supplied

    def phrases(text):
        tokens = words(text)
        return {tuple(tokens[i : i + 4]) for i in range(len(tokens) - 3)}

    return {
        "capitalized": sorted(capitals(left) & capitals(right)),
        "phrases": sorted(
            " ".join(x) for x in (phrases(left) & phrases(right)) - phrases(prompt)
        ),
    }


def compare(lang):
    paths = [ROOT / f"voice-{lang}-{m}.jsonl" for m in MODELS]
    if not all(p.is_file() for p in paths):
        return
    prompts = {r["id"]: r["request"] for r in requests(lang)}
    batches = []
    for path, model in zip(paths, MODELS, strict=True):
        batch = list(rows(path))
        data = {r["id"]: r["decision"] for r in batch}
        if (
            len(batch) != len(prompts)
            or data.keys() != prompts.keys()
            or any(r["model"] != model for r in batch)
        ):
            raise ValueError("coverage")
        batches.append(data)
    matched = {}
    counts = Counter()
    for a, b in product(prompts, repeat=2):
        left, right = batches[0][a], batches[1][b]
        kind = "matched" if a == b else "unmatched"
        if not left or not right:
            counts[kind + "_incomplete"] += 1
            continue
        overlap = shared(
            left, right, prompts[a] if a == b else prompts[a] + " " + prompts[b]
        )
        if a == b:
            matched[a] = overlap
        counts[kind] += 1
        for field, flags in overlap.items():
            counts[kind + "_" + field] += bool(flags)
    immutable(
        ROOT / f"voice-{lang}-overlap.json",
        {
            "training_ready": False,
            "matched": matched,
            "counts": counts,
            "sha256": {p.name: file_hash(p) for p in paths},
        },
    )
    print(lang, counts, matched)


if __name__ == "__main__":
    for language in ("en", "da"):
        compare(language)
