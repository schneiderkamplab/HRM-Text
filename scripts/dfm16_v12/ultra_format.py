"""Measure explicit final answer prefix misses, excluding internal reasoning."""

import csv
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.retained import BASE, OUT, TOKENIZER, bounds, load

STAGE = "sampled_dfm16_release_v1_20261205"
REQUEST = r"Return your final response as 'Final Answer: \boxed{<answer>}', where <answer> is the number or mathematical expression of the solution."


def classify(prompt, response):
    if prompt.count("<|turn>user") != 1 or not prompt.strip().endswith(
        REQUEST + "<turn|>\n<|turn>model"
    ):
        return None
    visible = response.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if not visible:
        return "empty"
    if "Final Answer:" in visible:
        return "present"
    return "missing_prefix"


def main():
    ((repo, (lo, hi)),) = bounds(STAGE, Coordinates(BASE / "removal-intervals.npy"))
    lo, hi = int(lo), int(hi)
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = load(BASE, "tokens.base")
    pattern = tok.encode(
        " your final response as 'Final Answer:", add_special_tokens=False
    ).ids
    hits = []
    for i in range(lo - 4097, hi, 8000000):
        match = i + np.flatnonzero(data[i : min(i + 8000000, hi)] == pattern[-1])
        match = match[match >= len(pattern) - 1]
        for offset, token in enumerate(reversed(pattern[:-1]), 1):
            match = match[data[match - offset] == token]
        hits.append(match)
    marks = np.concatenate(hits)
    print("marker", len(marks), flush=True)
    if not len(marks):
        raise ValueError("no markers")
    results = {}
    ledger = []

    def decode(a, b):
        return tok.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    for e in range(3):
        folder = BASE / f"epoch_{e}"
        a, b, x, y = [load(folder, k) for k in FIELDS]
        ids = np.flatnonzero((x >= lo) & (x < hi))
        with (folder / "inventory.csv").open() as f:
            expected = sum(
                int(r["rows"])
                for r in csv.DictReader(f)
                if r["response_source"] == repo
            )
        if len(ids) != expected or a[ids].min() < lo - 4097:
            raise ValueError("range")
        start = a[ids]
        ids = ids[marks.searchsorted(start) < marks.searchsorted(start + b[ids])]
        seen = set()
        counts = Counter()
        for j in ids:
            key = tuple(int(v[j]) for v in (a, b, x, y))
            if key in seen:
                raise ValueError("ambiguous target")
            seen.add(key)
            if not e:
                aa, bb, xx, yy = key
                results[key] = classify(decode(aa, bb), decode(xx, yy))
            status = results[key]
            counts[str(status)] += 1
            if status == "missing_prefix":
                ledger.append(
                    {
                        "epoch": e,
                        "index": int(j),
                        "coord": list(key),
                        "status": status,
                        "repo": repo,
                    }
                )
        if seen != results.keys() or not counts["present"]:
            raise ValueError("coverage")
        print(e, counts, flush=True)
    immutable_rows(OUT / "ultra-prefix-01.jsonl", ledger)
    immutable(
        OUT / "ultra-prefix-01.json",
        {
            "training_ready": False,
            "counts_per_epoch": counts,
            "marker_positions": len(marks),
        },
    )


if __name__ == "__main__":
    main()
