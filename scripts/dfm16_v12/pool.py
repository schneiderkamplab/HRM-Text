"""Reconstruct original-order records without generating permutations."""

import json
from collections import Counter
from multiprocessing import Pool

from scripts.dfm16_v12 import replay
from scripts.dfm16_v12.unique import Q as parent
from scripts.dfm16_v12.unique import rows

Q = parent / "quality"


def select():
    groups = {
        tuple(r[:3]): "large"
        for r in rows(parent / "binding-status.jsonl")
        if r[3] == "large"
    }
    groups.update(
        {
            tuple(s): reason
            for s, k, v, a, reason in rows(parent / "resolved.jsonl")
            if reason in ("numeric_review", "multiple", "disputed")
        }
    )
    for line in replay.lines():
        key = tuple(json.loads(line)[0][:3])
        reason = groups.pop(key, None)
        if reason:
            yield reason, line
    if groups:
        raise ValueError("missing sources")


def prepare(item):
    reason, line = item
    r = replay.prep.process(line)
    if r[3] != "ok":
        raise ValueError(r[:4])
    r[3] = reason
    return json.dumps(r, ensure_ascii=False), reason


if __name__ == "__main__":
    replay.init()
    Q.mkdir(exist_ok=True)
    counts = Counter()
    with Pool(16) as pool, (Q / "bindings.jsonl").open("x") as out:
        for record, reason in pool.imap(prepare, select(), chunksize=32):
            print(record, file=out)
            counts[reason] += 1
    if counts != {
        "large": 173265,
        "numeric_review": 43546,
        "multiple": 4697,
        "disputed": 25482,
    }:
        raise ValueError(counts)
    (Q / "bindings.json").write_text(json.dumps(counts))
