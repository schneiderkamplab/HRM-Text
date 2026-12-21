"""Count exact story target content including the previously admitted turns."""

import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_story5.build import PUB, load, read, write

from .build import DEST
from .index import OUT


def main():
    parts = read(DEST / "tokens.parts.json")
    base = parts["base_length"]
    tok = load(DEST / "tokens.suffix.npy")
    extra = load(PUB / "tokens.npy")
    assert np.array_equal(tok[-len(extra) :], extra)

    def key(arr, a, b, d):
        return b, d, hashlib.sha256(arr[a : a + b + d]).digest()

    wanted = Counter(
        key(extra, a, b, d) for _, _, a, b, d in read(PUB / "render.json")["targets"]
    )
    lengths = {k[:2] for k in wanted}

    def epoch(e):
        folder = DEST / f"epoch_{e}"
        a, b, c, d = [
            load(folder / (k + ".npy"))
            for k in ("inst_start", "inst_len", "resp_start", "resp_len")
        ]
        found = Counter()
        for i in range(0, len(a), 2000000):
            ix = np.flatnonzero(a[i : i + 2000000] >= base) + i
            for x, y, z, t in zip(
                a[ix].tolist(),
                b[ix].tolist(),
                c[ix].tolist(),
                d[ix].tolist(),
                strict=True,
            ):
                if (y, t) in lengths and x + y == z:
                    k = key(tok, x - base, y, t)
                    if k in wanted:
                        found[k] += 1
        assert found == Counter({k: v * 5 for k, v in wanted.items()}), (
            e,
            found.total(),
            len(found),
        )
        return {
            "epoch": e,
            "draws": found.total(),
            "tokens": sum((k[0] + k[1]) * n for k, n in found.items()),
            "response_tokens": sum(k[1] * n for k, n in found.items()),
        }

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(epoch, range(3)))
    print(results)
    write(OUT / "story-exposures.json", results)


if __name__ == "__main__":
    main()
