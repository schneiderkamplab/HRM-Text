"""Propose conversation holds for inspected defects and redundant raw code."""

import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import residual_notes
from scripts.dfm16_v12.math_output import flags
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.retained import BASE, OUT, TOKENIZER


def reason(text):
    before, marker, tail = text.rpartition("```python\n")
    if not marker or not tail.endswith("\n```<turn|>\n"):
        return None
    code = tail.removesuffix("\n```<turn|>\n")
    if not re.fullmatch(r"def solve\(values\):\n    return [^\n]+", code):
        return None
    if before.rstrip().endswith("\n" + code):
        return "raw_duplicate"
    if re.match(r"(?i)^the user (?:wants|asks|needs|is)\b", before):
        return "english_draft"
    return None


def main():
    residual_notes.main()
    proof = OUT / "diagnostic-notes.json"
    codes = OUT / "math-output-01.jsonl"
    if file_hash(codes) != load(OUT / "math-output-01.json")["sha256"]:
        raise ValueError("math output drift")
    arrays = [
        [np.load(BASE / f"epoch_{e}" / (k + ".npy"), "r") for k in FIELDS]
        for e in range(3)
    ]
    result = []

    def add(pid, coords, epochs, status):
        if len(epochs) != 3:
            raise ValueError("epoch count")
        for e, indices in enumerate(epochs):
            (j,) = indices
            if j < 0 or coords != [int(arr[j]) for arr in arrays[e]]:
                raise ValueError("coordinate drift")
        result.append({"id": pid, "coord": coords, "epochs": epochs, "status": status})

    for r in load(proof)["reviewed"]:
        if r["decision"] != "defect":
            continue
        if any(len(p) != r["end"] - r["start"] for p in r["positions"]):
            raise ValueError("conversation coverage")
        for draws in zip(*r["positions"], strict=True):
            (j,) = draws[0]
            add(
                r["id"],
                [int(arr[j]) for arr in arrays[0]],
                list(draws),
                "residual_inspection",
            )
    t = Tokenizer.from_file(str(TOKENIZER))
    tokens = np.load(BASE / "tokens.base.npy", "r")
    for r in rows(codes):
        x, y = r["coord"][2:]
        text = t.decode(tokens[x : x + y].tolist(), skip_special_tokens=False)
        if digest(text) != r["sha256"] or flags(text) != r["flags"]:
            raise ValueError("response drift")
        status = reason(text)
        if status:
            add(r["id"], r["coord"], r["epochs"], status)
    path = OUT / "residual-holds-01.jsonl"
    immutable_rows(path, result)
    report = {
        "training_ready": False,
        "inspection": file_hash(proof),
        "math": file_hash(codes),
        "sha256": file_hash(path),
        "counts": Counter(r["status"] for r in result),
        "distinct": len({tuple(r["coord"]) for r in result}),
    }
    immutable(OUT / "residual-holds-01.json", report)
    print(report)


if __name__ == "__main__":
    main()
