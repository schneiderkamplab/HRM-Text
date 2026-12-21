"""Restrict alternate Finnish label repairs to the initial unresolved subset."""

import argparse
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.silo_boxed import BASE, OUT, TOKENIZER, propose


def main(expanded=False):
    variant = "expanded" if expanded else "alternate"
    path = OUT / "silo-boxed-01.jsonl"
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    data = np.load(BASE / "tokens.base.npy", "r")

    def decode(a, b):
        return tokenizer.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    cache = {}
    ledger = []
    for r in rows(path):
        if r["status"] != "inspect":
            continue
        key = tuple(r["coord"])
        if key not in cache:
            a, b, x, y = key
            prompt = decode(a, b)
            answer = decode(x, y)
            if propose(prompt, answer)[1] != "inspect":
                raise ValueError("parent")
            task, status, text = propose(
                prompt, answer, alternate=True, expanded=expanded
            )
            delta = None
            if text:
                ids = tokenizer.encode(text, add_special_tokens=False).ids
                if (
                    tokenizer.decode(ids, skip_special_tokens=False) != text
                    or len(ids) + b > 4096
                    or tokenizer.encode(answer, add_special_tokens=False).ids
                    != data[x : x + y].tolist()
                ):
                    status = "encoding_hold"
                else:
                    delta = len(ids) - y
            cache[key] = {
                "task": task,
                "status": status,
                "delta": delta,
                "sha256": digest(text) if text else None,
            }
        ledger.append(r | cache[key])
    if len(cache) != 827 or len(ledger) != 3 * len(cache):
        raise ValueError("coverage")
    counts = Counter(r["task"] + "/" + r["status"] for r in cache.values())
    immutable_rows(OUT / f"silo-boxed-01-{variant}.jsonl", ledger)
    immutable(
        OUT / f"silo-boxed-01-{variant}.json",
        {
            "training_ready": False,
            "parent": file_hash(path),
            "counts_per_epoch": counts,
        },
    )
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--expanded", action="store_true")
    main(parser.parse_args().expanded)
