import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_european_ultra import ROOT

from .index import BASE, ULTRA, P, ranges


def main():
    P.mkdir(exist_ok=True)
    parts = {r["path"]: r["start"] for r in ranges() if r["source"] == ULTRA}
    folder = Path(next(iter(parts))).parents[1]
    tasks = json.loads((folder / "prepared.json").read_text())["parts"]

    def calc(t):
        src = Path(t["original_path"])
        with (ROOT / "input" / src.relative_to(ROOT.absolute() / "tokenized")).open(
            "rb"
        ) as f:
            langs = np.array(
                [
                    lang
                    for line in f
                    for lang in [line.split(b'"', 4)[3]]
                    * line.count(b'"role": "assistant"')
                ]
            )
        orig = np.load(src / "resp_start.npy")
        assert (
            len(orig) == len(langs)
            and set(langs) <= {b"en", b"zh"}
            and (orig[1:] > orig[:-1]).all()
        )
        r = np.load(Path(t["path"]) / "resp_start.npy")
        ix = orig.searchsorted(r)
        assert np.array_equal(orig[ix], r)
        return np.stack((r + parts[t["path"]], langs[ix] == b"en"), axis=1)

    with ThreadPoolExecutor(8) as pool:
        a = np.concatenate(list(pool.map(calc, tasks)))
    coords = Coordinates(BASE / "removal-intervals.npy")
    x = coords.project(a[:, 0])
    valid = coords.project(a[:, 0] + 1) > x
    print(len(x), valid.sum(), a[valid, 1].sum())
    np.save(P / "ultra.npy", np.stack((x[valid], a[valid, 1]), axis=1))


if __name__ == "__main__":
    main()
