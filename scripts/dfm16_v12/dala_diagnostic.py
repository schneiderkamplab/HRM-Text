"""Reconcile reviewed pair decisions with actual epoch exposures and blind controls."""

from collections import Counter, defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import MODELS, OUT, votes
from scripts.dfm16_v12.dala_edits import kind


def controls(records):
    buckets = defaultdict(list)
    for r in records:
        a, b = r["votes"]
        if a == b and a in {"accept", "reject"}:
            buckets[(r["family"], r["edit"], r["first"], a)].append(r["id"])
    pairs = []
    for (family, edit, first, vote), rejects in sorted(buckets.items()):
        if vote != "reject":
            continue
        accepts = buckets.get((family, edit, first, "accept"))
        if accepts:
            choose = lambda k: digest(["dala-01", k])
            pairs.append(
                (
                    len(rejects),
                    family,
                    edit,
                    first,
                    min(rejects, key=choose),
                    min(accepts, key=choose),
                )
            )
    selected = []
    used = set()
    for _, family, edit, first, a, b in sorted(pairs, reverse=True):
        if family in used or len(used) >= 12:
            continue
        used.add(family)
        selected.extend([a, b])
    return sorted(selected, key=lambda k: digest(["masked-01", k]))


def main(name):
    proof = OUT / "dala-positions-01.json"
    hashes = load(proof)["sha256"]
    if any(file_hash(OUT / f) != h for f, h in hashes.items()):
        raise ValueError("position drift")
    path = OUT / f"{name}.jsonl"
    data = {p["id"]: p for p in rows(path)}
    if len(data) != {"rotated": 10907, "dala": 14600}[name]:
        raise ValueError("sample coverage")
    files = [OUT / f"{name}-{model}.jsonl" for model in MODELS]
    checks = [votes(f, m, data.keys()) for f, m in zip(files, MODELS, strict=True)]
    counts = Counter()
    epochs = [Counter() for _ in range(3)]
    groups = defaultdict(Counter)
    keyed = {}
    for pos in rows(OUT / "dala-positions-01.jsonl"):
        key = pos["id"]
        if key not in data:
            continue
        p = data[key]
        edit = kind(p["source"], p["correction"])
        if (
            key in keyed
            or (edit == "copy") != p["acceptable"]
            or p.get("first_epoch", 0) != pos["first"]
        ):
            raise ValueError("pair mismatch")
        decisions = [c[key] for c in checks]
        entry = pos | {"family": p["family"], "edit": edit, "votes": decisions}
        keyed[key] = entry
        outcome = "/".join(decisions)
        counts[outcome] += 1
        groups[f"{p['family']}/{edit}/{pos['first']}"][outcome] += 1
        for e, draws in enumerate(pos["positions"]):
            if draws:
                if len(draws) != 2 or draws[0] == draws[1]:
                    raise ValueError("pair draws")
                epochs[e][outcome] += 1
    if keyed.keys() != data.keys():
        raise ValueError("missing positions")
    blind = []
    keys = []
    for i, k in enumerate(controls(keyed.values())):
        packet = {
            f: data[k][f] for f in ("language", "source", "correction", "acceptable")
        }
        blind.append(packet)
        keys.append(keyed[k] | {"index": i, "sha256": digest(packet)})
    if not blind:
        raise ValueError("no controls")
    outputs = [OUT / f"{name}-diagnostic-{tag}.jsonl" for tag in ("blind", "key")]
    for f, items in zip(outputs, (blind, keys), strict=True):
        immutable_rows(f, items)
    report = {
        "training_ready": False,
        "models": list(MODELS),
        "unique": counts,
        "by_epoch": epochs,
        "groups": dict(groups),
        "blind": len(blind),
        "sha256": {f.name: file_hash(f) for f in [proof, *files, *outputs]},
    }
    immutable(OUT / f"{name}-diagnostic.json", report)
    print(name, counts, epochs, len(blind))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("sample", choices=("rotated", "dala"))
    main(parser.parse_args().sample)
