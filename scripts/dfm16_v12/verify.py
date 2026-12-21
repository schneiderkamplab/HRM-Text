"""Count actual prompt-target spans across all v11 epoch arrays."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v7.build import FIELDS, lookup, make
from scripts.dfm16_v12.unique import LOG, OUT, P, Q, load, rows


def main():
    matches = list(rows(Q / "matches.jsonl"))
    if len(matches) != 343478 or any(len(r[7]) != 1 for r in matches):
        raise ValueError("source match coverage")
    ids = [r[7][0][-2] for r in matches if r[6] == "sampled"]
    old = [r[3] for r in matches]
    if len(set(ids)) != len(ids) or set(ids) & set(old):
        raise ValueError("ambiguous matches")
    keys = load(LOG / "eligibility", "keys")
    eligible = np.asarray(keys[ids + old])
    table = make(eligible)
    expected = load(LOG / "eligibility", "counts")[ids]
    report = []
    for e in range(3):
        data = [load(OUT / f"epoch_{e}", f) for f in FIELDS[:4]]
        counts = np.zeros(len(eligible), dtype=np.int64)
        for start in range(0, len(data[0]), 2000000):
            _, idx = lookup(
                table,
                eligible,
                *[v[start : start + 2000000].astype("i8") for v in data],
            )
            np.add.at(counts, idx, 1)
        if counts[len(ids) :].any() or not np.array_equal(
            expected[:, e], counts[: len(ids)]
        ):
            raise ValueError("multiplicity")
        report.append(
            {
                "epoch": e,
                "observed": Counter(counts[: len(ids)].tolist()),
                "legacy_draws": int(counts[len(ids) :].sum()),
            }
        )
        print(report[-1], flush=True)
    hold = {k: r.decode() for k, i, u, row, j, r in load(P, "holds").tolist()}
    missing = Counter(hold.get(r[7][0][-2], r[6]) for r in matches if r[6] != "sampled")
    (Q / "verified.json").write_text(
        json.dumps({"epochs": report, "absent": missing}, indent=2)
    )


if __name__ == "__main__":
    main()
