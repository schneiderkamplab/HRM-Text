"""Reconcile held schema proposals with the full original-order campaign."""

from collections import Counter, defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.schema_repair import DEST, Q


def compare(proposals, selected):
    ids = set()
    spans = {}
    prompts = defaultdict(list)
    for i, row, j, _, k, _, p, t, *_ in proposals:
        if k in ids or (i, row, j) in spans:
            raise ValueError("duplicate proposal")
        ids.add(k)
        spans[i, row, j] = k
        prompts[digest(p)].append((k, digest(t)))
    matches = []
    seen = set()
    for i, row, j, _, k, _, p, t, *_ in selected:
        if k in seen:
            raise ValueError("duplicate selection")
        seen.add(k)
        conflicts = {k} if k in ids else set()
        if (i, row, j) in spans:
            conflicts.add(spans[i, row, j])
        for candidate in sorted(conflicts):
            matches.append([candidate, k, "source"])
        for candidate, target in prompts.get(digest(p), []):
            matches.append(
                [candidate, k, "same" if target == digest(t) else "conflicting"]
            )
    return matches, len(seen)


def main():
    report = DEST / "screen-01.json"
    for f, h in load(report)["sha256"].items():
        if file_hash(DEST / f) != h:
            raise ValueError("input drift")
    decisions = list(rows(DEST / "screen-01.jsonl"))
    records = list(rows(DEST / "candidates.jsonl"))
    if [r[4] for r in records] != [r["id"] for r in decisions]:
        raise ValueError("identity")
    selected = Q / "quality" / "combined" / "selected.jsonl"
    receipt = selected.parent / "receipt.json"
    matches, count = compare(records, rows(selected))
    if count != load(receipt)["rows"]:
        raise ValueError("selection coverage")
    pending = {r["id"] for r in decisions if not r["reasons"]}
    blocked = {r[0] for r in matches}
    result = {
        "training_ready": False,
        "checked": count,
        "proposals": len(records),
        "matches": matches,
        "pending": sorted(pending - blocked),
        "pins": {str(f): file_hash(f) for f in (report, selected, receipt)},
    }
    immutable(DEST / "combined-01.json", result)
    print(count, len(pending - blocked), Counter(r[2] for r in matches))


if __name__ == "__main__":
    main()
