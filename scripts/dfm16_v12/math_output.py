"""Find visible drafting text and repeated code by original response identity."""

import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_pairs.policy import ROOT, read
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS, project
from scripts.dfm16_v12.retained import BASE, OUT, TOKENIZER


def flags(text):
    before, marker, after = text.partition("```python")
    if not marker:
        return []
    reasons = []
    if re.search(
        r"(?im)^\s*(?:the user (?:wants|asks|needs|is)|reference implementation:|requirement breakdown:)",
        before,
    ):
        reasons.append("draft")
    if re.search(r"(?m)^\s*def solve\(", before) and re.search(
        r"(?m)^\s*def solve\(", after
    ):
        reasons.append("duplicate")
    return reasons


def main():
    records = np.load(ROOT / "targets.npy", "r")
    mapping = [r for r in read("conversation-map") if r["task"] == "math-code"]
    if any(r["end"] != r["start"] + 1 for r in mapping):
        raise ValueError("multi-turn math")
    coords, intact = project(
        records[[r["start"] for r in mapping]],
        Coordinates(BASE / "removal-intervals.npy"),
    )
    targets = {int(coords[i, 2]): i for i in np.flatnonzero(intact)}
    if len(targets) != intact.sum() or not targets:
        raise ValueError("ambiguous response")
    wanted = np.array(sorted(targets), dtype=np.int64)
    found = {}
    for e in range(3):
        a, b, x, y = [np.load(BASE / f"epoch_{e}" / (k + ".npy"), "r") for k in FIELDS]
        seen = set()
        for start in range(0, len(x), 1000000):
            part = x[start : start + 1000000]
            ids = np.flatnonzero((part >= wanted[0]) & (part <= wanted[-1]))
            for j in ids[np.isin(part[ids], wanted, kind="sort")] + start:
                key = int(x[j])
                i = targets[key]
                if int(y[j]) != coords[i, 3] or key in seen:
                    raise ValueError("response length or multiplicity")
                seen.add(key)
                coord = [int(arr[j]) for arr in (a, b, x, y)]
                r = found.setdefault(
                    key,
                    {
                        "id": mapping[i]["id"],
                        "language": mapping[i]["language"],
                        "coord": coord,
                        "epochs": [],
                    },
                )
                if r["coord"] != coord or len(r["epochs"]) != e:
                    raise ValueError("epoch identity")
                r["epochs"].append([int(j)])
        if seen != found.keys():
            raise ValueError("epoch coverage")
        print(e, len(found), flush=True)
    t = Tokenizer.from_file(str(TOKENIZER))
    tokens = np.load(BASE / "tokens.base.npy", "r")
    results = []
    counts = Counter()
    for key in sorted(found):
        r = found[key]
        a, b, x, y = r["coord"]
        text = t.decode(tokens[x : x + y].tolist(), skip_special_tokens=False)
        reasons = flags(text)
        if reasons:
            counts["/".join(reasons)] += 1
            results.append(r | {"flags": reasons, "sha256": digest(text)})
    path = OUT / "math-output-01.jsonl"
    immutable_rows(path, results)
    report = {
        "training_ready": False,
        "mapped": len(mapping),
        "intact": len(targets),
        "matched": len(found),
        "counts": counts,
        "sha256": file_hash(path),
    }
    immutable(OUT / "math-output-01.json", report)
    print(report)


if __name__ == "__main__":
    main()
