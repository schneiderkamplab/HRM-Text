"""Reconcile the three exclusion ledgers with their replacement dialogues."""

from collections import Counter

from dfm12.io import file_hash, rows
from scripts.dfm16_scale.patch import OUT
from scripts.dfm16_story_calibration import immutable


def main():
    seen = set()
    links = {}
    counts = Counter()
    sources = Counter()
    draws = [0, 0, 0]
    pins = {}
    for name in ("exclusions", "math-repair/exclusions", "runaway"):
        path = OUT / f"{name}.jsonl"
        pins[name] = file_hash(path)
        for r in rows(path):
            coord = tuple(r["coord"])
            if coord in seen:
                raise ValueError(coord)
            seen.add(coord)
            sources[r["stage"]] += 1
            counts[r.get("reason", name)] += 1
            for e, positions in enumerate(r["epochs"]):
                draws[e] += len(positions)
    for name in ("repair/repair", "blank-repair/answer", "math-repair/math"):
        path = OUT / f"{name}-packets.jsonl"
        pins[name] = file_hash(path)
        for p in rows(path):
            coord = tuple(p["coord"])
            if coord not in seen or coord in links:
                raise ValueError(coord)
            links[coord] = p["id"]
    result = {
        "held": len(seen),
        "unreplaced": len(seen) - len(links),
        "repaired": len(links),
        "draws_removed": draws,
        "by_stage": sources,
        "by_reason": counts,
    }
    print(result)
    immutable(
        OUT / "changes.json",
        {
            **result,
            "pins": pins,
            "replacements": [[list(k), v] for k, v in links.items()],
        },
    )


if __name__ == "__main__":
    main()
