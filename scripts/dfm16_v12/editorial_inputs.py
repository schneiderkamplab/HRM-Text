"""Reconcile a pinned editorial trial against its complete delivery parent."""

from collections import Counter
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12 import tool_delivery_check, tool_inspection
from scripts.dfm16_v12.trial_inputs import verify_subset

PINS = {
    "reviewed-tools-01": "5a48c47bdcbfc609a2d5c46fb85186de23f093b5315c121c6c0a443ef1614149",
    "editorial-750-stubs12": "bbfe2a0bcb779234b0b2ac136eabaca052eb65bc70209d4493259db3145cabad",
    "editorial-678-stubs12": "fd1dc6743a993fc2b5dd793e8664d1b35c66dee27d0bd2114863a07121935067",
    "editorial-600-stubs11": "3bb5d01a9990aecabd20907b0872e72f0fb43b5b34fda19b0c73260a1c3885a5",
    "editorial-525-stubs10": "1a49f0ed605af055c38900cdcdb2136b1e06a70b4de91223dd6d7c035b2dfce9",
    "editorial-500-stubs09": "d73a488c7b32b17edbc9b563d473f4ed7f145748c24770db62beee6dd88c15e6",
    "editorial-450-stubs08": "f1254af14554129034a68170ddf170244540344f56ecdaeaea0ff605a3c1214c",
    "editorial-400-stubs06": "aedef3830d4a610dbf617f00752662720dc5f24f7ca215a1c1f17baea8e7aaa1",
}


def reconcile(data, excluded, decisions, groups):
    blocked = {}
    for packet, note in decisions:
        if note["id"] != packet["id"]:
            raise ValueError("editorial packet order")
        if note["decision"] != "clear":
            a, b, j = packet["source"][:3]
            blocked[a, b] = min(j, blocked.get((a, b), j))
    ids = set(data[:, 0].tolist())
    if len(ids) != len(data) or any(not g <= ids for g in groups.values()):
        raise ValueError("editorial parent coverage")
    expected = []
    keep = []
    for index, (k, a, _, b, j, *_) in enumerate(data.tolist()):
        reasons = [key for key, group in groups.items() if k in group]
        if (a, b) in blocked and j >= blocked[a, b]:
            reasons.append("inspection")
        if reasons:
            expected.append(
                {
                    "id": k,
                    "reasons": sorted(
                        reasons,
                        key=("collections", "literal", "inspection", "stubs").index,
                    ),
                }
            )
        else:
            keep.append(index)
    if expected != excluded:
        raise ValueError("editorial exclusion drift")
    return keep


def verify(root):
    if root.name == "reviewed-tools-01":
        from scripts.dfm16_v12.reviewed_tools import prepare

        if file_hash(root / "receipt.json") != PINS[root.name]:
            raise ValueError("reviewed receipt drift")
        return prepare(root)
    if root.name not in PINS or file_hash(root / "checked.json") != PINS[root.name]:
        raise ValueError("unknown editorial snapshot")
    tool_delivery_check.main()
    _, count, version = root.name.split("-")
    parent = root.parent
    base = parent / "delivery-screened-01"
    checked = load(root / "checked.json")
    receipt = load(root / "receipt.json")
    dst = root / "patch-493980"
    src = base / dst.name
    loader = load(dst / "loader.json")
    inspection = parent / f"inspection-{count}.json"
    audit = load(inspection)
    stub = base / f"stubs-{version.removeprefix('stubs')}.json"
    screen = load(stub)
    pins = {
        root / "receipt.json": checked["receipt"],
        root / "exclusions.jsonl": checked["excluded"],
        base / "checked.json": receipt["delivery"],
        dst / "loader.json": receipt["loader"],
        dst / "rows.npy": loader["indices_sha256"],
        dst / "tokens.suffix.npy": loader["tokens_sha256"],
        inspection: receipt["inspection"],
        parent / "manual-input.jsonl": tool_inspection.PIN,
        stub: receipt["stubs"],
        stub.with_suffix(".jsonl"): screen["findings"],
        parent / "selected.jsonl": screen["selected"],
    }
    groups = {"stubs": {r["id"] for r in rows(stub.with_suffix(".jsonl"))}}
    for key, filename, field in (
        ("literal", "literal-review-02", "flags"),
        ("collections", "collections-review-01", "hold"),
    ):
        report = base / (filename + ".json")
        decisions = report.with_suffix(".jsonl")
        pins[report] = receipt[key]
        pins[decisions] = load(report)["decisions"]
        pins[base / (filename.replace("-review", "") + ".json")] = load(report)[
            "report"
        ]
        groups[key] = {r["id"] for r in rows(decisions) if r[field]}
    if any(file_hash(p) != h for p, h in pins.items()):
        raise ValueError("editorial pins")
    packets = list(rows(parent / "manual-input.jsonl"))
    notes = (
        Path(tool_inspection.__file__)
        .with_name("tool_inspection.tsv")
        .read_text()
        .splitlines()[: int(count)]
    )
    excluded = list(rows(root / "exclusions.jsonl"))
    old, tokens, new, packed = [
        np.load(p / f, "r")
        for p in (src, dst)
        for f in ("rows.npy", "tokens.suffix.npy")
    ]
    if (
        checked["training_ready"]
        or receipt["training_ready"]
        or receipt["overlap"]
        or screen["parent"] != receipt["delivery"]
        or screen["checked"] != len(old)
        or screen["held"] != len(groups["stubs"])
        or checked["remaining"] != len(packets) - int(count)
        or len(notes) != int(count)
        or tool_inspection.reconcile(packets, notes) != audit["decisions"]
        or Counter("+".join(r["reasons"]) for r in excluded) != checked["counts"]
        or len(new) != loader["checked"]
        or len(new) != receipt["rows"]
        or len(packed) != receipt["tokens"]
        or int(new[:, 7].sum()) != receipt["labels"]
    ):
        raise ValueError("editorial coverage")
    keep = reconcile(
        old,
        excluded,
        zip(packets[: int(count)], audit["decisions"], strict=True),
        groups,
    )
    verify_subset(old, tokens, new, packed, keep)
