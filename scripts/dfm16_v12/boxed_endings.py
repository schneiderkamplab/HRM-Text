"""Find empty or repeated final boxes in retained UltraData and Silo responses."""

import csv
import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import file_hash
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.silo_labels import BASE, OUT, STAGE, TOKENIZER, bounds, load
from scripts.dfm16_v12.ultra_format import STAGE as ULTRA

DEFECTS = {"duplicate_box", "empty_box"}


def classify(prompt, response):
    if prompt.count("<|turn>user") != 1 or r"\boxed" not in prompt:
        return None
    return ending(response)


def ending(response):
    final = response.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    lines = [line.strip() for line in final.splitlines() if line.strip()]
    if not lines:
        return None
    tail = lines[-1].strip("$").strip()
    if not re.fullmatch(r"\\boxed\{.*\}", tail) or tail.count(r"\boxed") != 1:
        return None
    if not tail[7:-1].strip():
        return "empty_box"
    if len(lines) > 1 and lines[-2] == lines[-1]:
        return "duplicate_box"
    return None


def main():
    tok = Tokenizer.from_file(str(TOKENIZER))
    marker = tok.token_to_id("boxed")
    if marker is None:
        raise ValueError("marker")
    tokens = load(BASE, "tokens.base")
    coords = Coordinates(BASE / "removal-intervals.npy")
    groups = [g for stage in (STAGE, ULTRA) for g in bounds(stage, coords)]
    ledger = []
    for repo, (lo, hi) in groups:
        lo, hi = int(lo), int(hi)
        marks = np.concatenate(
            [
                i + np.flatnonzero(tokens[i : min(hi + 4097, i + 8000000)] == marker)
                for i in range(lo, hi + 4097, 8000000)
            ]
        )
        print(repo, len(marks), flush=True)
        results = {}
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
            if len(ids) != expected or y[ids].max() > 4096:
                raise ValueError("range")
            start = x[ids]
            end = start + y[ids]
            left = marks.searchsorted(start)
            right = marks.searchsorted(end)
            last = marks[np.maximum(right, 1) - 1]
            empty = tokens[last + 1] == tok.token_to_id("{}")
            candidates = ids[
                ((right - left >= 2) | empty) & (right > left) & (end - last <= 128)
            ]
            seen = set()
            for j in candidates:
                key = tuple(int(v[j]) for v in (a, b, x, y))
                if key in seen:
                    raise ValueError("duplicate")
                seen.add(key)
                if not e:
                    aa, bb, xx, yy = key
                    tail = tok.decode(
                        tokens[max(xx, xx + yy - 300) : xx + yy].tolist(),
                        skip_special_tokens=False,
                    )
                    status = None
                    if ending(tail):
                        status = classify(
                            *(
                                tok.decode(
                                    tokens[u : u + n].tolist(),
                                    skip_special_tokens=False,
                                )
                                for u, n in [(aa, bb), (xx, yy)]
                            )
                        )
                    results[key] = status
                if results[key]:
                    ledger.append(
                        {
                            "repo": repo,
                            "epoch": e,
                            "index": int(j),
                            "coord": list(key),
                            "status": results[key],
                        }
                    )
            if seen != results.keys():
                raise ValueError("coverage")
            print(e, Counter(results.values()), flush=True)
    if len(groups) != 3 or not ledger:
        raise ValueError("inventory")
    path = OUT / "boxed-endings-01.jsonl"
    immutable_rows(path, ledger)
    immutable(
        OUT / "boxed-endings-01.json",
        {
            "training_ready": False,
            "sha256": file_hash(path),
            "counts": Counter(r["status"] for r in ledger if r["epoch"] == 0),
        },
    )


if __name__ == "__main__":
    main()
