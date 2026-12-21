"""Repair literal answer labels only when no supplied answer is present."""

from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.silo_contracts import BASE, OUT, TOKENIZER, classify


def propose(prompt, answer):
    kind = classify(prompt, answer)
    if kind not in ("plain_translated", "mixed_translated", "other_boxed_translated"):
        raise ValueError("not a clean label candidate")
    task = kind.removesuffix("_translated")
    visible = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").rstrip()
    line = visible.split("\n")[-1].strip()
    start, sep, end = answer.rpartition(line)
    if not sep or end.strip() != "<turn|>":
        raise ValueError("tail")
    target = "Final Answer:" if task == "mixed" else "Answer:"
    return task, "translated", start + target + line[line.index(":") + 1 :] + end


def main():
    path = OUT / "silo-contracts-02.jsonl"
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    data = np.load(BASE / "tokens.base.npy", "r")

    def decode(a, b):
        return tokenizer.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    cache = {}
    ledger = []
    for r in rows(path):
        if not r["status"].endswith("_translated"):
            continue
        key = tuple(r["coord"])
        if key not in cache:
            a, b, x, y = key
            prompt = decode(a, b)
            answer = decode(x, y)
            task, status, text = propose(prompt, answer)
            ids = tokenizer.encode(text, add_special_tokens=False).ids
            if (
                tokenizer.decode(ids, skip_special_tokens=False) != text
                or len(ids) + b > 4096
                or tokenizer.encode(answer, add_special_tokens=False).ids
                != data[x : x + y].tolist()
            ):
                raise ValueError("round trip")
            cache[key] = {
                "task": task,
                "status": status,
                "delta": len(ids) - y,
                "sha256": digest(text),
            }
        ledger.append(r | cache[key])
    if not cache or len(ledger) != 3 * len(cache):
        raise ValueError("coverage")
    counts = Counter(r["task"] + "/" + r["status"] for r in cache.values())
    immutable_rows(OUT / "silo-boxed-01-contracts.jsonl", ledger)
    immutable(
        OUT / "silo-boxed-01-contracts.json",
        {
            "training_ready": False,
            "parent": file_hash(path),
            "counts_per_epoch": counts,
        },
    )
    print(counts)


if __name__ == "__main__":
    main()
