"""Find explicit Finnish RESPOND/SKIP contracts and check visible label spelling."""

import csv
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.retained import BASE, OUT, TOKENIZER, bounds, load

STAGE = "sampled_dfm16_silo_finnish_v1_20261208"


def verdict(prompt, answer):
    if 'Vastaa joko "RESPOND",' not in prompt or 'tai "SKIP",' not in prompt:
        return None
    final = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if final in ("RESPOND", "SKIP"):
        return "literal"
    if final.casefold() in ("ohita", "vastaa", "hyppää yli"):
        return "translated"
    if final.startswith("Please provide the text you would like me to translate."):
        return "translation_request"
    return "inspect"


def collect(marker_text, classify):
    tok = Tokenizer.from_file(str(TOKENIZER))
    marker = tok.encode(marker_text, add_special_tokens=False).ids[0]
    tokens = load(BASE, "tokens.base")
    coords = Coordinates(BASE / "removal-intervals.npy")
    groups = list(bounds(STAGE, coords))
    stats = []
    for repo, (lo, hi) in groups:
        lo, hi = int(lo), int(hi)
        marks = np.concatenate(
            [
                i + np.flatnonzero(tokens[i : min(i + 8000000, hi)] == marker)
                for i in range(max(0, lo - 4097), hi, 8000000)
            ]
        )
        print(repo, len(marks), flush=True)
        for e in range(3):
            folder = BASE / f"epoch_{e}"
            with (folder / "inventory.csv").open() as stream:
                expected = sum(
                    int(r["rows"])
                    for r in csv.DictReader(stream)
                    if r["response_source"] == repo
                )
            a, b, x, y = [
                load(folder, k)
                for k in ("inst_start", "inst_len", "resp_start", "resp_len")
            ]
            ids = np.flatnonzero((x >= lo) & (x < hi))
            if len(ids) != expected or a[ids].min() < lo - 4097:
                raise ValueError("range")
            start = a[ids]
            left = np.searchsorted(marks, start)
            right = np.searchsorted(marks, start + b[ids])
            counts = Counter()
            for j in ids[left < right]:
                aa, bb, xx, yy = (int(v[j]) for v in (a, b, x, y))
                prompt = tok.decode(
                    tokens[aa : aa + bb].tolist(), skip_special_tokens=False
                )
                answer = tok.decode(
                    tokens[xx : xx + yy].tolist(), skip_special_tokens=False
                )
                kind = classify(prompt, answer)
                if kind:
                    counts[kind] += 1
                    stats.append(
                        {
                            "repo": repo,
                            "epoch": e,
                            "index": int(j),
                            "coord": [aa, bb, xx, yy],
                            "status": kind,
                        }
                    )
            print(e, expected, counts, flush=True)
    if len(groups) != 2:
        raise ValueError("groups")
    return stats


def main():
    stats = collect("RESPOND", verdict)
    sets = [{tuple(r["coord"]) for r in stats if r["epoch"] == e} for e in range(3)]
    if not sets[0] or sets[0] != sets[1] or sets[0] != sets[2]:
        raise ValueError("epoch identity")
    immutable_rows(OUT / "silo-labels-v2.jsonl", stats)
    immutable_rows(
        OUT / "silo-label-holds.jsonl",
        [r for r in stats if r["status"] in ("translated", "translation_request")],
    )
    immutable(
        OUT / "silo-labels-v2.json",
        {
            "training_ready": False,
            "counts": [
                Counter(r["status"] for r in stats if r["epoch"] == e) for e in range(3)
            ],
        },
    )


if __name__ == "__main__":
    main()
