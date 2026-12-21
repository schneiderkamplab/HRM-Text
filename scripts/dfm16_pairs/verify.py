"""Reconcile policy decisions against the published candidate, by physical response position."""

import hashlib
import json
from collections import Counter

import numpy as np

from scripts.dfm16_pairs.build import DEST, PARENT, ROOT
from scripts.dfm16_pairs.pairs import by_language
from scripts.dfm16_pairs.policy import read


def main():
    m = np.load(ROOT / "policy.npy", "r")
    records = np.load(ROOT / "targets.npy", "r")
    z = np.load(ROOT / "features.npy", "r")["label"]
    p = np.load(ROOT / "peers.npy", "r")
    signature = hashlib.sha256(m).hexdigest()
    meta = json.loads((DEST / "metadata.json").read_text())
    if meta["training_ready"] or meta["review_policy_sha256"] != signature:
        raise ValueError("metadata")
    counts = Counter()
    for lang, shards in by_language().items():
        local = Counter()
        for _, s in shards:
            sl = slice(s["left"], s["right"])
            ids = np.flatnonzero(m[sl] == 0) + s["left"]
            if np.any(p[ids] < 0) or np.any(m[p[ids]]):
                raise ValueError(lang)
            local.update(
                dict(
                    zip(
                        ("no", "yes", "correction"),
                        map(int, np.bincount(z[ids], minlength=3)),
                        strict=True,
                    )
                )
            )
        if (
            not local["yes"]
            or local["no"] != local["yes"]
            or local["correction"] != 2 * local["yes"]
        ):
            raise ValueError(lang)
        counts.update(local)
    blocked = {r["id"] for name in ["serialization", "premature"] for r in read(name)}
    for r in read("conversation-map"):
        a, b = r["start"], r["end"]
        if b <= a or (b > a + 1 and np.any(m[a:b] != m[a])):
            raise ValueError(r["id"])
        if (r["flags"] or r["id"] in blocked or r["language"] == "fo") and not m[a]:
            raise ValueError(r["id"])
        if not m[a]:
            counts["conversations"] += 1
            counts["synthetic_targets"] += b - a
    if sum(counts.values()) - counts["conversations"] != np.count_nonzero(m == 0):
        raise ValueError("accounting")
    receipts = []
    for epoch in range(3):
        folder = DEST / f"epoch_{epoch}"
        receipt = json.loads((folder / "review.json").read_text())
        mapping = np.load(ROOT / f"epoch-{epoch}.npy", "r")
        excluded = np.load(folder / "excluded_parent_rows.npy", "r")
        actual = np.load(folder / "resp_start.npy", "r")
        parent = np.load(PARENT / folder.name / "resp_start.npy", "r")
        if (
            len(parent) - len(excluded) != len(actual)
            or len(actual) != receipt["rows"]
            or receipt["policy_sha256"] != signature
        ):
            raise ValueError(epoch)
        live = np.ones(len(parent), dtype=bool)
        live[excluded] = False
        rank = np.cumsum(live, dtype=np.int32)
        for i in range(0, len(m), 1000000):
            sl = slice(i, i + 1000000)
            rows = mapping[sl]
            keep = m[sl] == 0
            if not np.array_equal((rows >= 0) & live[rows], keep):
                raise ValueError((epoch, i))
            if not np.array_equal(actual[rank[rows[keep]] - 1], records["x"][sl][keep]):
                raise ValueError((epoch, i, "offset"))
        receipts.append(receipt)
        print(epoch, counts, flush=True)
    (ROOT / "verified.json").write_text(
        json.dumps({"retained": counts, "epochs": receipts}, indent=2)
    )


if __name__ == "__main__":
    main()
