"""Repack only argument-screened targets without deterministic result flags."""

import argparse

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12 import tool_math_holds
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.screened_patch import compact, publish


def select(ids, findings):
    flagged = set()
    for r in findings:
        if r["id"] in flagged or r["status"] not in ("hold", "inspect"):
            raise ValueError("unexpected finding")
        flagged.add(r["id"])
    if len(set(ids)) != len(ids) or not flagged <= set(ids):
        raise ValueError("target coverage")
    return [i for i, k in enumerate(ids) if k not in flagged]


def main(stage):
    root = Q / stage
    tool_math_holds.main(stage)
    check = root / "manual-readback.json"
    for f, h in load(check)["hashes"].items():
        if file_hash(root / f) != h:
            raise ValueError("input drift")
    report = root / "tool-math-holds-01.json"
    path = root / "tool-math-holds-01.jsonl"
    if file_hash(path) != load(report)["holds"]:
        raise ValueError("hold drift")
    name = "patch-831258" if stage == "initial" else "patch-493980"
    src = root / "screened" / name
    data = np.load(src / "rows.npy", "r")
    tokens = np.load(src / "tokens.suffix.npy", "r")
    ids = data[:, 0].tolist()
    keep = select(ids, rows(path))
    keep_set = set(keep)
    proposal = [{"patch_index": i, "id": ids[i]} for i in keep]
    exposure = [
        {
            "id": k,
            "exposure": "unflagged" if i in keep_set else "excluded",
            "flagged_prefixes": [],
        }
        for i, k in enumerate(ids)
    ]
    selected, packed = compact(data, tokens, proposal, exposure)
    if selected[:, 0].tolist() != [ids[i] for i in keep]:
        raise ValueError("identity")
    for row, i in zip(selected, keep, strict=True):
        a, b = map(int, (row[5], data[i, 5]))
        n = int(row[6] + row[7])
        if not np.array_equal(tokens[b : b + n], packed[a : a + n]):
            raise ValueError("token drift")
    publish(
        root,
        root / "math-screened-01",
        name,
        selected,
        packed,
        {"readback": file_hash(check), "math": file_hash(report)},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
