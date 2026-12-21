"""Recheck the union of all three draws using direct token equality."""

import json

from scripts.dfm16_pairs.exact import verify
from scripts.dfm16_qualify.build import ROOT, D
from scripts.dfm16_v6.compact import V5, Q, V, guard, load


def main():
    omitted = (load(D, "policy") != 0) | (load(Q, "withdraw") != 0)
    omitted[load(V, "strict-drop")] = True
    p = load(ROOT, "peers")
    for e in [1, 2]:
        new = load(V, f"rotation-{e}")[:, 1]
        omitted[new] = False
        omitted[p[new]] = False
    n = verify(
        load(ROOT, "targets"),
        load(ROOT, "features"),
        load(V5, "tokens.base"),
        p,
        omitted,
    )
    print(n, flush=True)
    (V / "exact.json").write_text(json.dumps({"unique_pairs": n}))


if __name__ == "__main__":
    guard()
    main()
