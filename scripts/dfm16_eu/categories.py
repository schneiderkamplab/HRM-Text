"""Measure the inherited epoch-zero routing labels."""

import numpy as np

from scripts.dfm16_story5.build import load, read, write

from .build import DEST
from .index import OUT


def main():
    folder = DEST / "epoch_0"
    c = load(folder / "category_id.npy")
    names = ["general_or_uncertain", "math_code_agentic", "language_chat_translation"]
    assert c.max() < len(names)
    t = np.zeros((3, 3), dtype=np.int64)
    a, b = [load(folder / f"{k}_len.npy") for k in ("inst", "resp")]
    for start in range(0, len(c), 2000000):
        s = slice(start, start + 2000000)
        for j, w in enumerate([None, a[s], b[s]]):
            t[j] += np.bincount(c[s], weights=w, minlength=3).astype(np.int64)
    r = read(folder / "review.json")
    assert (
        t[0].sum() == r["rows"]
        and t[2].sum() == r["response_tokens"]
        and t[1:].sum() == r["tokens"]
    )
    results = {
        k: {
            "rows": int(n),
            "sampled_tokens": int(x + y),
            "response_tokens": int(y),
            "percent": round(100 * int(x + y) / r["tokens"], 2),
        }
        for k, (n, x, y) in zip(names, t.T, strict=True)
    }
    print(results)
    write(OUT / "routing-epoch0.json", results)


if __name__ == "__main__":
    main()
