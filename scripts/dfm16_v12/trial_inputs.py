"""Resolve a trial variant and authenticate its tool patch before use."""

import numpy as np

from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12.tool_math_patch import select


def variant(stage, math_screened, editorial=None):
    if editorial is not None:
        from scripts.dfm16_v12.editorial_inputs import PINS

        if stage != "combined" or math_screened or editorial not in PINS:
            raise ValueError("editorial variant")
        return editorial, stage + "_" + editorial.replace("-", "_")
    if stage not in ("initial", "combined"):
        raise ValueError("trial stage")
    return (
        ("math-screened-01", stage + "_math01")
        if math_screened
        else ("screened", stage)
    )


def verify_math(root, stage):
    parent = root.parent
    receipt = read(root / "receipt.json")
    name = "patch-831258" if stage == "initial" else "patch-493980"
    patch = root / name
    loader = read(patch / "loader.json")
    findings = parent / "tool-math-holds-01.jsonl"
    holds = parent / "tool-math-holds-01.json"
    proof = parent / "manual-readback.json"
    if (
        receipt["training_ready"]
        or receipt["overlap"]
        or receipt["math"] != sha(holds)
        or receipt["readback"] != sha(proof)
        or receipt["loader"] != sha(patch / "loader.json")
        or loader["tokens_sha256"] != sha(patch / "tokens.suffix.npy")
        or loader["indices_sha256"] != sha(patch / "rows.npy")
        or read(holds)["holds"] != sha(findings)
        or read(holds)["report"] != sha(parent / "tool-math-01.json")
    ):
        raise ValueError("math receipt drift")
    reports = [proof, parent / "tool-math-01.json"]
    if stage == "combined":
        arithmetic = parent / "arithmetic-01.json"
        if read(holds)["arithmetic"] != sha(arithmetic):
            raise ValueError("arithmetic receipt drift")
        reports.append(arithmetic)
    for report in reports:
        for path, h in read(report)["hashes"].items():
            if sha(parent / path) != h:
                raise ValueError("math input drift")
    from dfm12.io import rows

    expected = {
        r["id"] for report in reports[1:] for r in rows(report.with_suffix(".jsonl"))
    }
    if {r["id"] for r in rows(findings)} != expected:
        raise ValueError("result exclusion coverage")
    prior = parent / "screened" / name
    data = np.load(prior / "rows.npy", "r")
    tokens = np.load(prior / "tokens.suffix.npy", "r")
    selected = np.load(patch / "rows.npy", "r")
    packed = np.load(patch / "tokens.suffix.npy", "r")
    keep = select(data[:, 0].tolist(), rows(findings))
    verify_subset(data, tokens, selected, packed, keep)


def verify_subset(data, tokens, selected, packed, keep):
    offset = 0
    for row, i in zip(selected, keep, strict=True):
        original = data[i].copy()
        start = int(original[5])
        length = int(original[6] + original[7])
        original[5] = offset
        if (
            start < 0
            or min(original[6:]) <= 0
            or start + length > len(tokens)
            or not np.array_equal(row, original)
            or not np.array_equal(
                tokens[start : start + length], packed[offset : offset + length]
            )
        ):
            raise ValueError("math subset drift")
        offset += length
    if not offset or offset != len(packed):
        raise ValueError("math token coverage")
