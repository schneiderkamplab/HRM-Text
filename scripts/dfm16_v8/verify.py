"""Reconcile the v7 partition, suffix and all sampled v6 positions independently."""

import csv
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_v6.compact import FLOOR, policy
from scripts.dfm16_v7 import verify
from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.census import OUT as PARENT
from scripts.dfm16_v8.recover import LEGACY, NEM, OUT, Q
from split_tokens import SplitTokens


def inspect():
    prior = load(V, "holds")
    held = load(Q, "holds")
    recovered = load(Q, "recovered")
    changes = load(Q, "changes")
    previous = load(V, "changes")
    if not np.array_equal(
        np.sort(np.r_[held["k"], recovered[:, 0]]), np.sort(prior["k"])
    ):
        raise ValueError("partition")
    if not np.array_equal(changes[: len(previous)], previous):
        raise ValueError("old changes")
    new = changes[len(previous) :]
    if not np.array_equal(new[:, :5], recovered[recovered[:, 6] >= 0, :5]):
        raise ValueError("edits")
    if not np.array_equal(policy(), load(OUT, "removal-intervals")):
        raise ValueError("floor")
    storage = SplitTokens(OUT)
    start = len(storage.base)
    prefix = load(PARENT, "tokens.suffix")
    if not (OUT / "tokens.base.npy").samefile(
        BASE / "tokens.base.npy"
    ) or not np.array_equal(prefix, storage.suffix[: len(prefix)]):
        raise ValueError("backing")
    pos = len(prefix)
    keys = load(LOG / "eligibility", "keys")
    flags = {k for i, u, k in map(json.loads, (Q / "flags.jsonl").open())}
    kinds = Counter()
    counts = Counter()
    last = None
    z = 0
    for k, i, u, row, j, idx, loc, n, y in recovered:
        a, b, x, h = keys[k]
        source = "nemotron" if i in NEM else "dolci" if i in LEGACY else "icelandic"
        counts[source] += 1
        if k in flags:
            counts[source + "_flagged"] += 1
        if loc >= 0:
            if last != idx:
                part = np.fromfile(Q / "parts" / f"{idx}.bin", dtype="<i4")
                last = idx
            if new[z, 5:].tolist() != [start + pos, n, start + pos + n, y]:
                raise ValueError("coordinate")
            span = storage.suffix[pos : pos + n + y]
            if not np.array_equal(span, part[loc : loc + n + y]):
                raise ValueError("tokens")
            answer = span[n:]
            pos += n + y
            z += 1
            if (
                n == b
                and y == h
                and np.array_equal(span[:n], storage.base[a : a + b])
                and np.array_equal(answer, storage.base[x : x + h])
            ):
                raise ValueError("no change")
            if answer[-1] != 50 and not np.array_equal(answer, storage.base[x : x + h]):
                raise ValueError("prose")
            counts[source + "_edited"] += 1
        else:
            answer = storage.base[x : x + h]
        if (
            51 in answer
            or 50 in answer[:-1]
            or 105 in answer
            or 46 in answer
            or 47 in answer
        ):
            raise ValueError("leak")
        if (
            answer[-1] == 50
            and answer[-2] == 49
            and np.count_nonzero(answer == 48) == np.count_nonzero(answer == 49)
        ):
            kinds["call"] += 1
        elif (
            answer[-2:].tolist() == [106, 107] and 48 not in answer and 49 not in answer
        ):
            kinds["answer"] += 1
        else:
            raise ValueError("end")
    if pos != len(storage.suffix):
        raise ValueError("suffix")
    result = {
        "recovered": len(recovered),
        "reencoded": len(new),
        "remaining": len(held),
        "counts": dict(counts),
        "targets": dict(kinds),
        "ledger": len(flags),
        "ledger_still_held": len(flags.intersection(held["k"])),
    }
    print(result, flush=True)
    (Q / "integrity.json").write_text(json.dumps(result, indent=2))


def epoch(e):
    info = verify.verify(e)
    caps = json.loads((FLOOR / "agreement-caps.json").read_text())[
        "excluded_original_source_ranges"
    ]
    table = {
        (r["stage"], r["response_source"]): int(r["rows"])
        for r in csv.DictReader((OUT / f"epoch_{e}" / "inventory.csv").open())
    }
    if any(table.get((r["stage"], r["source"]), 0) for r in caps):
        raise ValueError("caps")
    previous = json.loads((PARENT / f"epoch_{e}" / "review.json").read_text())
    ids = load(Q, "recovered")[:, 0]
    draws = int(load(LOG / "eligibility", "counts")[ids, e].sum())
    if previous["rows"] + draws != info["rows"]:
        raise ValueError("draw count")
    info.update(recovered_draws=draws, token_delta=info["tokens"] - previous["tokens"])
    return info


if __name__ == "__main__":
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    verify.OUT = OUT
    verify.V = Q
    if sys.argv[1] == "inspect":
        inspect()
    else:
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(epoch, range(3)))
        (Q / "verified.json").write_text(json.dumps(results, indent=2))
