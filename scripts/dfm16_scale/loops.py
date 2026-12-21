"""Differentiate formatting, intentional repetition and corrupted chat completions."""

from collections import Counter

import numpy as np

from dfm12.io import digest, rows
from scripts.dfm16_scale.inventory import OUT, T, array, sources
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable_rows


def main():
    decode = text()
    data, _ = sources()
    base, suffix = (array(T, "tokens." + k) for k in ("base", "suffix"))
    cases = []
    for p in rows(OUT / "live.jsonl"):
        if not p["mask"] & 2:
            continue
        a, b, x, y = p["coord"]
        t = (
            base[x : x + y]
            if x < len(base)
            else suffix[x - len(base) : x - len(base) + y]
        )
        hits = np.r_[0, np.flatnonzero(t[8:] != t[:-8]) + 1, len(t) - 7]
        i = np.argmax(np.diff(hits))
        start = int(hits[i])
        width = int(hits[i + 1] - hits[i] + 7)
        unit = decode(x + start, 8)
        src = data[p["range"]]["source"] if p["range"] < len(data) else "suffix"
        q, s = decode(a, b), decode(x, y)
        cases.append(
            {
                **p,
                "source": src,
                "sha": digest([q, s]),
                "unit": unit,
                "start": start,
                "width": width,
                "tail": y - start - width,
                "empty": not unit.strip(),
                "prompt": q[-200:],
                "end": s[-140:],
            }
        )
    immutable_rows(OUT / "loops.jsonl", cases)
    print(Counter(r["unit"][:28] for r in cases).most_common(10))
    print(
        Counter(r["source"].split("__")[0] for r in cases if r["empty"]).most_common(12)
    )
    print(
        Counter(
            r["source"].split("__")[0]
            for r in cases
            if not r["empty"] and r["tail"] < 6
        ).most_common(12)
    )


if __name__ == "__main__":
    main()
