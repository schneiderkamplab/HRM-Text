"""Repack the delivery patch with collection holds and a pinned inspection prefix."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import tool_delivery_check, tool_inspection
from scripts.dfm16_v12.screened_patch import compact, publish
from scripts.dfm16_v12.tool_deliverables import ROOT
from scripts.dfm16_v12.trial_inputs import verify_subset


def reasons(data, notes, holds, literals=frozenset()):
    # Earlier source turns remain usable. A later turn inherits unresolved history.
    blocked = {}
    for (i, row, j), reason in notes:
        if reason not in ("clear", "hold", "inspect"):
            raise ValueError("editorial outcome")
        if reason != "clear":
            blocked[i, row] = min(blocked.get((i, row), j), j)
    result = []
    for k, i, _, row, j, *_ in data:
        flags = []
        if k in holds:
            flags.append("collections")
        if k in literals:
            flags.append("literal")
        if (i, row) in blocked and j >= blocked[i, row]:
            flags.append("inspection")
        result.append(flags)
    return result


def main(stubs=False, numeric=False, units=False, version=0):
    version = max(version, 3 if units else 2 if numeric else int(stubs))
    tool_delivery_check.main()
    tool_inspection.main()
    count = len(
        Path(tool_inspection.__file__)
        .with_name("tool_inspection.tsv")
        .read_text()
        .splitlines()
    )
    inspection = ROOT / f"inspection-{count:03}.json"
    audit = load(inspection)
    inputs = {r["id"]: r["source"][:3] for r in rows(ROOT / "manual-input.jsonl")}
    notes = [(inputs[d["id"]], d["decision"]) for d in audit["decisions"]]
    parent = ROOT / "delivery-screened-01"
    report = parent / "collections-review-01.json"
    evidence = load(report)
    outcomes = report.with_suffix(".jsonl")
    if (
        file_hash(outcomes) != evidence["decisions"]
        or file_hash(parent / "collections-01.json") != evidence["report"]
    ):
        raise ValueError("decision drift")
    holds = {r["id"] for r in rows(outcomes) if r["hold"]}
    name = "patch-493980"
    src = parent / name
    data = np.load(src / "rows.npy", "r")
    tokens = np.load(src / "tokens.suffix.npy", "r")
    ids = data[:, 0].tolist()
    if not holds <= set(ids) or len(holds) != evidence["held"]:
        raise ValueError("collection holds")
    literal_report = parent / "literal-review-02.json"
    literal = load(literal_report)
    decisions = literal_report.with_suffix(".jsonl")
    if (
        file_hash(decisions) != literal["decisions"]
        or file_hash(parent / "literal-02.json") != literal["report"]
    ):
        raise ValueError("literal screen drift")
    literals = {r["id"] for r in rows(decisions) if r["flags"]}
    if not literals or not literals <= set(ids):
        raise ValueError("literal coverage")
    flags = reasons(data.tolist(), notes, holds, literals)
    extra = {}
    if version:
        from scripts.dfm16_v12.tool_stubs import screen

        blocked, extra["stubs"] = screen(ids, version=version)
        for k, row_flags in zip(ids, flags, strict=True):
            if k in blocked:
                row_flags.append("stubs")
    keep = [i for i, f in enumerate(flags) if not f]
    exposure = [
        {"id": k, "exposure": "excluded" if f else "unflagged", "flagged_prefixes": []}
        for k, f in zip(ids, flags, strict=True)
    ]
    selected, packed = compact(
        data, tokens, [{"patch_index": i, "id": ids[i]} for i in keep], exposure
    )
    verify_subset(data, tokens, selected, packed, keep)
    dest = ROOT / (f"editorial-{count:03}" + (f"-stubs{version:02}" if version else ""))
    pins = {
        **extra,
        "inspection": file_hash(inspection),
        "literal": file_hash(literal_report),
        "collections": file_hash(report),
        "delivery": file_hash(parent / "checked.json"),
    }
    publish(ROOT, dest, name, selected, packed, pins)
    path = dest / "exclusions.jsonl"
    immutable_rows(
        path, [{"id": k, "reasons": f} for k, f in zip(ids, flags, strict=True) if f]
    )
    verify_subset(
        data,
        tokens,
        np.load(dest / name / "rows.npy", "r"),
        np.load(dest / name / "tokens.suffix.npy", "r"),
        keep,
    )
    totals = Counter("+".join(f) for f in flags if f)
    immutable(
        dest / "checked.json",
        {
            "training_ready": False,
            "receipt": file_hash(dest / "receipt.json"),
            "remaining": audit["remaining"],
            "counts": totals,
            "excluded": file_hash(path),
        },
    )
    print(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stubs", action="store_true")
    parser.add_argument(
        "--numeric",
        action="store_true",
        help="Include stubs and numerical result checks",
    )
    parser.add_argument(
        "--units",
        action="store_true",
        help="Include prior checks, unit errors and base64 placeholders",
    )
    parser.add_argument("--screen-version", type=int, choices=range(13), default=0)
    args = parser.parse_args()
    main(args.stubs, args.numeric, args.units, args.screen_version)
