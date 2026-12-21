"""Reconcile proposed schema fixes with journal evidence and held prefixes."""

import hashlib
import json
from collections import Counter

from audit_pipeline import review
from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import duplicates, tool_math
from scripts.dfm16_v12.argument_evidence import flags
from scripts.dfm16_v12.audit_results import MODELS
from scripts.dfm16_v12.schema_review import DEST, PROMPT, Q, packets
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v12.unique import P
from scripts.dfm16_v12.unique import load as array


def screen(records, checks, seen):
    blocked = set()
    table = []
    for r in records:
        i, _, _, _, k, _, p, t, ms, tools = r
        reasons = []
        if any(c[str(k)]["decision"] != "accept" for c in checks):
            reasons.append("review")
        issues = list(flags(ms, tools, i not in (5532, 5533)))
        if issues:
            reasons.append("arguments")
        math = list(tool_math.discrepancies(ms, Counter()))
        if math:
            reasons.append("result")
        prefixes = [
            digest([ms[: pos + 1], tools])
            for pos, m in enumerate(ms)
            if m["role"] == "assistant"
        ]
        if not prefixes or ms[-1]["role"] != "assistant":
            raise ValueError("target")
        if reasons:
            blocked.add(prefixes[-1])
        table.append(
            {
                "id": k,
                "reasons": reasons,
                "arguments": issues,
                "results": math,
                "prefixes": prefixes,
                "hash": duplicates.digest(p, t).hex(),
            }
        )
    for row in table:
        if blocked.intersection(row["prefixes"]) and not row["reasons"]:
            row["reasons"].append("rejected_prefix")
        if row["hash"] in seen:
            row["reasons"].append("duplicate")
        if not row["reasons"]:
            seen.add(row["hash"])
    return table


def main():
    report = load(DEST / "comparison.json")
    pins = report["sha256"].copy()
    if any(file_hash(DEST / f) != h for f, h in pins.items()):
        raise ValueError("candidate drift")
    records = list(rows(DEST / "candidates.jsonl"))
    ids = {str(r[4]) for r in records}
    items = list(packets())
    if (
        len(records) != 295
        or len(ids) != 295
        or len(items) != 295
        or {r[0] for r in items} != ids
    ):
        raise ValueError("coverage")
    checks = []
    for model in MODELS:
        stamp = hashlib.sha256(
            json.dumps([items, model, PROMPT, review.VERSION]).encode()
        ).hexdigest()
        path = DEST / "journal" / f"{model}-{stamp[:12]}.jsonl"
        last = read_votes(rows(path), model, ids)
        if [last[k] for k, _, _ in items] != list(rows(DEST / f"{model}.jsonl")):
            raise ValueError("journal drift")
        pins[str(path.relative_to(DEST))] = file_hash(path)
        checks.append(last)
    held = {
        int(k): (int(i), int(u), int(row), int(j), reason)
        for k, i, u, row, j, reason in array(P, "holds").tolist()
        if str(k) in ids
    }
    for i, row, j, _, k, u, *_ in records:
        if held.pop(k) != (
            i,
            u,
            row,
            j,
            b"missing_call_ids" if i in (5532, 5533) else b"missing_result",
        ):
            raise ValueError("hold identity")
    dup = load(DEST / "duplicates.json")
    if dup["checked"] <= 0 or dup["distinct"] != len(
        {duplicates.digest(r[6], r[7]) for r in records}
    ):
        raise ValueError("duplicate coverage")
    seen = {h for k, h in dup["matches"]}
    for path in (Q / "pilot.jsonl", Q / "quality" / "initial" / "selected.jsonl"):
        pins["../" + str(path.relative_to(Q))] = file_hash(path)
        for r in rows(path):
            if str(r[4]) in ids:
                raise ValueError("recovery overlap")
            seen.add(duplicates.digest(r[6], r[7]).hex())
    table = screen(records, checks, seen)
    path = DEST / "screen-01.jsonl"
    immutable_rows(path, table)
    for f in (path, DEST / "duplicates.json", DEST / "comparison.json"):
        pins[f.name] = file_hash(f)
    counts = Counter("+".join(r["reasons"]) or "inspect" for r in table)
    immutable(
        DEST / "screen-01.json",
        {"training_ready": False, "counts": counts, "sha256": pins},
    )
    print(counts)


if __name__ == "__main__":
    main()
