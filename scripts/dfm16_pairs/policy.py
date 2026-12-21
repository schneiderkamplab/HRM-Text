"""Reversible exclusions and deterministic paired stratification. Counts are assistant targets."""

import csv
import hashlib
import json
from collections import Counter, defaultdict

import numpy as np

from scripts.dfm16_pairs.pairs import ROOT, by_language
from scripts.dfm16_pairs.review import conversations
from scripts.dfm16_quality_judges import MODELS

BITS = {
    1: "invalid",
    2: "conflict",
    4: "duplicate",
    8: "split",
    16: "negative_reference",
    32: "unpaired",
    64: "glyph_risk",
    128: "label_review",
    256: "correction_review",
    512: "sampling",
    1024: "synthetic_damage",
    2048: "conversation_review",
    4096: "prior_fo",
    8192: "incomplete_review",
    16384: "premature_argument",
    32768: "serialization_or_syntax",
}


def read(name):
    with (ROOT / (name + ".jsonl")).open() as f:
        yield from map(json.loads, f)


def votes(name, expected, key="verdicts"):
    result = {}
    for row in read(name):
        v = row[key]
        if (
            row.get("models", row.get("judges")) != list(MODELS[:2])
            or len(v) != 2
            or set(v) - {"accept", "reject", None}
            or row["id"] in result
        ):
            raise ValueError((name, row))
        result[row["id"]] = v
    if set(result) != expected:
        raise ValueError((name, len(result), len(expected)))
    return result


def balance(ids, labels, family):
    rng = np.random.default_rng(
        int.from_bytes(
            hashlib.sha256(("dfm16-v4/" + family).encode()).digest()[:8], "little"
        )
    )
    classes = [ids[labels[ids] == k] for k in (0, 1)]
    count = min(map(len, classes))
    if not count:
        raise ValueError(family)
    return np.concatenate(
        [rng.choice(c, len(c) - count, replace=False) for c in classes]
    )


def dala(m):
    p = np.load(ROOT / "peers.npy", "r")
    z = np.load(ROOT / "features.npy", "r")["label"]
    damage = np.load(ROOT / "corruption.npy", "r")
    m[(damage & 11) != 0] |= 64
    sample = list(read("samples"))
    predictions = votes("predictions", {r["id"] for r in sample if r["label"] != 2})
    repairs = votes(
        "corrections",
        {
            r["id"]
            for r in sample
            if r["correction"] is not None and r["text"] != r["correction"]
        },
    )
    audit = defaultdict(Counter)
    for r in sample:
        i = r["id"]
        a = audit[r["source"]]
        if r["label"] != z[i] or r["peer"] != p[i]:
            raise ValueError(i)
        if i in predictions:
            wrong = ["accept", "reject"][z[i]]
            n = predictions[i].count(wrong)
            if None in predictions[i]:
                m[i] |= 8192
                a["incomplete"] += 1
            else:
                a[f"label_{z[i]}_dissent_{n}"] += 1
            if n == 2:
                m[i] |= 128
        if i in repairs:
            n = repairs[i].count("reject")
            if None in repairs[i]:
                m[i] |= 8192
                a["incomplete"] += 1
            else:
                a[f"correction_reject_{n}"] += 1
            if n == 2:
                m[i] |= 256
    flagged = np.flatnonzero((m != 0) & (p >= 0))
    m[p[flagged]] |= m[flagged]
    result = []
    for lang, shards in sorted(by_language().items()):
        for fam in sorted({k for k, _ in shards}):
            ids = np.concatenate(
                [
                    np.arange(s["left"], s["right"], dtype=np.int32)
                    for k, s in shards
                    if k == fam
                ]
            )
            m[ids[(p[ids] < 0) & (m[ids] == 0)]] = 32
            available = ids[m[ids] == 0]
            drop = balance(available, z, fam)
            m[drop] = 512
            m[p[drop]] = 512
            left = ids[m[ids] == 0]
            no, yes, co = map(int, np.bincount(z[left], minlength=3))
            if (
                no != yes
                or co != 2 * yes
                or np.any(m[p[left]])
                or not np.array_equal(np.sort(p[left]), np.sort(left))
            ):
                raise ValueError(fam)
            result.append(
                dict(
                    language=lang,
                    family=fam,
                    total=len(ids),
                    eligible=len(available),
                    no=no,
                    yes=yes,
                    correction=co,
                    **{
                        v: int(np.count_nonzero(m[ids] & k))
                        for k, v in BITS.items()
                        if k <= 512 or k == 8192
                    },
                )
            )
    (ROOT / "dala-screen.json").write_text(json.dumps(audit, indent=2))
    with (ROOT / "balanced.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=result[0])
        w.writeheader()
        w.writerows(result)
    print("DaLA", sum(r["no"] for r in result), flush=True)


def synthetic(m):
    serialization = {r["id"] for r in read("serialization")}
    premature = {r["id"] for r in read("premature")}
    sampled = {r["id"]: r["sampled"] for r in conversations()}
    screen = votes("synthetic-screen", set(sampled), "decisions")
    stats = defaultdict(Counter)
    for r in read("conversation-map"):
        a = stats[r["language"] + "/" + r["task"]]
        reason = 4096 if r["language"] == "fo" else 0
        if r["id"] in serialization:
            reason |= 32768
            a["serialization_or_syntax"] += 1
        if r["id"] in premature:
            reason |= 16384
            a["premature"] += 1
        if r["flags"]:
            reason |= 1024
        if r["id"] in screen:
            n = screen[r["id"]].count("reject")
            if None in screen[r["id"]]:
                reason |= 8192
                a["incomplete"] += 1
            elif sampled[r["id"]]:
                a[f"sample_reject_{n}"] += 1
            if n == 2:
                reason |= 2048
        m[r["start"] : r["end"]] = reason
        a["total"] += 1
        a["damage"] += bool(reason & 1024)
        a["review_hold"] += bool(reason & 2048)
        a["kept"] += not reason
    if len(stats) != 114 or sum(a["total"] for a in stats.values()) != 875000:
        raise ValueError("coverage")
    (ROOT / "synthetic-summary.json").write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    m = np.load(ROOT / "reasons.npy").astype(np.uint16)
    dala(m)
    synthetic(m)
    np.save(ROOT / "policy.npy", m)
    (ROOT / "bits.json").write_text(json.dumps(BITS, indent=2))
