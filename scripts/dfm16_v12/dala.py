"""Reconcile inherited DaLA rotations and sample by family, label and edit length."""

from collections import defaultdict

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.index import BASE, ROOT
from scripts.dfm16_pairs.pairs import by_language
from scripts.dfm16_qualify.scan import TOKENIZER
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v6.compact import Q, V, load
from scripts.dfm16_v6.plan import expanded
from scripts.dfm16_v12.residual import OUT, D


def sample(ids, delta, rng):
    buckets = [
        list(rng.permutation(ids[np.sign(delta) == sign])) for sign in (-1, 0, 1)
    ]
    for _ in range(min(len(ids), 100)):
        bucket = buckets.pop(0)
        while not bucket:
            bucket = buckets.pop(0)
        yield int(bucket.pop())
        buckets.append(bucket)


def novel(ids, seen):
    fresh = ids[~seen[ids]]
    seen[ids] = True
    return fresh


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    data, f, peers = (load(ROOT, name) for name in ("targets", "features", "peers"))
    tokens = load(BASE, "tokens")
    tok = Tokenizer.from_file(str(TOKENIZER))
    live = (load(D, "policy") == 0) & (load(Q, "withdraw") == 0)
    live[load(V, "strict-drop")] = False
    rng = np.random.default_rng(160012)
    report, packets = {}, []
    seen = np.zeros(len(data), dtype=bool)
    rotated, coverage = [], []
    rotation_rng = np.random.default_rng(1600121)
    languages = by_language()
    for epoch in range(3):
        if epoch:
            if epoch == 2:
                old, new = expanded(1).T
                live[new], live[old] = False, True
            old, new = expanded(epoch).T
            if not live[old].all() or live[new].any():
                raise ValueError("rotation")
            live[old], live[new] = False, True
        for lang, shards in languages.items():
            families = defaultdict(list)
            for family, shard in shards:
                start, end = shard["left"], shard["right"]
                labels = f["label"][start:end]
                families[family].append(
                    start + np.flatnonzero(live[start:end] & np.isin(labels, [0, 1]))
                )
            hashes = []
            for family, parts in families.items():
                ids = np.concatenate(parts)
                co = peers[ids]
                label = f["label"][ids]
                src = f["src"][ids]
                hashes.append(src)
                if (
                    np.any(co < 0)
                    or not live[co].all()
                    or np.any(peers[co] != ids)
                    or np.any(f["label"][co] != 2)
                    or np.any(f["src"][co] != src)
                    or np.any((f["dst"][co] == src) != (label == 1))
                    or label.sum() * 2 != len(ids)
                ):
                    raise ValueError((epoch, family))
                report.setdefault(family, []).append(
                    {
                        "epoch": epoch,
                        "language": lang,
                        "yes_copy": int(label.sum()),
                        "no_change_required": int(len(ids) - label.sum()),
                        "acceptability_tokens": int(data["y"][ids].sum()),
                        "correction_tokens": int(data["y"][co].sum()),
                    }
                )
                ids = novel(ids, seen)
                co = peers[ids]
                label = f["label"][ids]
                if epoch:
                    if label.any():
                        raise ValueError("unexpected new positive")
                    coverage.append(
                        {
                            "epoch": epoch,
                            "family": family,
                            "language": lang,
                            "new_pairs": len(ids),
                            "sampled": min(100, len(ids)),
                        }
                    )
                delta = (
                    data["y"][co].astype("i8")
                    - 2
                    - data["b"][ids]
                    + 5
                    + f["prefix"][ids]
                )
                for value in (0, 1):
                    mask = label == value
                    for i in sample(
                        ids[mask], delta[mask], rotation_rng if epoch else rng
                    ):
                        j = int(peers[i])
                        a = int(data["a"][i])
                        x = int(data["x"][j])
                        source = tokens[
                            a + int(f["prefix"][i]) : a + int(data["b"][i]) - 5
                        ]
                        target = tokens[x : x + int(data["y"][j]) - 2]
                        (rotated if epoch else packets).append(
                            {
                                **({"first_epoch": epoch} if epoch else {}),
                                "id": f"{i}/{j}",
                                "language": lang,
                                "family": family,
                                "acceptable": bool(value),
                                "source": tok.decode(source.tolist()),
                                "correction": tok.decode(target.tolist()),
                                "delta": len(target) - len(source),
                            }
                        )
            all_src = np.concatenate(hashes)
            if len(np.unique(all_src)) != len(all_src):
                raise ValueError(("repeated prompt", lang, epoch))
    if len(report) != 73 or len(languages) != 50:
        raise ValueError((len(report), len(languages)))
    immutable_rows(OUT / "dala.jsonl", packets)
    immutable(OUT / "dala-counts.json", report)
    if len({r["id"] for r in rotated}) != sum(r["sampled"] for r in coverage):
        raise ValueError("rotation sample coverage")
    immutable_rows(OUT / "rotated.jsonl", rotated)
    immutable(OUT / "rotated-counts.json", coverage)
    print(len(rotated), sum(r["new_pairs"] for r in coverage))


if __name__ == "__main__":
    main()
