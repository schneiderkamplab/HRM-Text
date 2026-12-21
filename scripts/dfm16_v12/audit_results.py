"""Reconcile completed vote files without promoting any candidates."""

from collections import Counter, defaultdict

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.residual import OUT
from scripts.dfm16_v12.schema_repair import DEST
from scripts.dfm16_v12.story_sources import MODELS


def votes(path, model, ids):
    result = {}
    for r in rows(path):
        key = r["id"]
        decision = r["decision"]
        if (
            key in result
            or r["model"] != model
            or r["attempt"] not in (1, 2)
            or decision not in ("accept", "reject", None)
        ):
            raise ValueError(f"invalid vote {key}")
        result[key] = decision or "unresolved"
    if result.keys() != ids:
        raise ValueError("vote coverage")
    return result


def group(name, row):
    if name == "candidates":
        return str(row[4]), name
    fields = {
        "held": ("language", "task"),
        "fresh": ("language", "task"),
        "rotated": ("first_epoch", "language", "family"),
        "dala": ("language", "acceptable"),
        "ultra": ("task_proxy", "thinking", "length_bin"),
        "silo": ("task_proxy", "thinking", "length_bin"),
    }
    return row["id"], "/".join([name, *(str(row[k]) for k in fields[name])])


def retained_votes(root, groups, paths):
    proof = load(root / "v11-reconciled.json")
    fixes = root / "formatted.jsonl"
    positions = root / "v11-reconciled.jsonl"
    if (
        file_hash(fixes) != proof["formatted"]
        or file_hash(positions) != proof["positions"]
    ):
        raise ValueError("coverage proof changed")
    edits = {p["id"] for p in rows(fixes)}
    if len(edits) != 118 or any(not groups[k].startswith("fresh/") for k in edits):
        raise ValueError("wrong correction group")
    if {p["id"] for p in rows(positions)} != groups.keys():
        raise ValueError("identity mismatch")
    results = []
    for path, model in zip(paths, MODELS, strict=True):
        result = votes(path, model, groups.keys())
        result.update(votes(root / f"formatted-{model}.jsonl", model, edits))
        results.append(result)
    return results


def report(root, names, prefix):
    inputs = [root / (name + ".jsonl") for name in names]
    groups = {}
    for name, path in zip(names, inputs, strict=True):
        for row in rows(path):
            key, label = group(name, row)
            if key in groups:
                raise ValueError("duplicate candidate")
            groups[key] = label
    paths = [root / (prefix + m + ".jsonl") for m in MODELS]
    if not all(p.exists() for p in paths):
        print(names, "awaiting votes")
        return
    if names == ["held", "fresh"]:
        extra = [root / f"formatted-{m}.jsonl" for m in MODELS]
        if not all(p.is_file() for p in extra):
            print(names, "awaiting corrected votes")
            return
        results = retained_votes(root, groups, paths)
        inputs.extend([root / "v11-reconciled.json", root / "formatted.jsonl", *extra])
        prefix = "reconciled-"
    else:
        results = [
            votes(p, m, groups.keys()) for p, m in zip(paths, MODELS, strict=True)
        ]
    counts = defaultdict(Counter)
    totals = Counter()
    for key, label in groups.items():
        outcome = "/".join(v[key] for v in results)
        counts[label][outcome] += 1
        totals[outcome] += 1
    immutable(
        root / (prefix + "comparison.json"),
        {
            "training_ready": False,
            "models": list(MODELS),
            "groups": dict(counts),
            "totals": totals,
            "sha256": {p.name: file_hash(p) for p in inputs + paths},
        },
    )
    print(names, totals)


def main():
    report(DEST, ["candidates"], "")
    report(OUT, ["held", "fresh"], "")
    for name in ("silo", "ultra", "dala", "rotated"):
        if name == "rotated" and not (OUT / "rotated.jsonl").exists():
            continue
        report(OUT, [name], name + "-")


if __name__ == "__main__":
    main()
