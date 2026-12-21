"""Repack the argument-screened subset and recheck boundaries and loader masks."""

import argparse
import tempfile
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v9 import loader
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.unique import OUT


def compact(data, tokens, proposal, exposure):
    expected = [
        (i, r["id"])
        for i, r in enumerate(exposure)
        if r["exposure"] == "unflagged" and not r["flagged_prefixes"]
    ]
    if not expected or expected != [(r["patch_index"], r["id"]) for r in proposal]:
        raise ValueError("screen mismatch")
    if len(exposure) != len(data) or data[:, 0].tolist() != [r["id"] for r in exposure]:
        raise ValueError("identity")
    selected = data[[i for i, _ in expected]].copy()
    packed = np.empty(int(selected[:, 6:].sum()), dtype=tokens.dtype)
    offset = 0
    for row in selected:
        start, n, y = map(int, row[5:])
        if min(n, y) <= 0 or start < 0 or start + n + y > len(tokens):
            raise ValueError("bounds")
        packed[offset : offset + n + y] = tokens[start : start + n + y]
        row[5] = offset
        offset += n + y
    return selected, packed


def main(stage):
    root = Q / stage
    final = root / "screened"
    name = "patch-831258" if stage == "initial" else "patch-493980"
    src = root / name
    screen = load(root / "argument-screen.json")
    proof = load(root / "argument-exposure.json")
    if screen["exposure_sha256"] != file_hash(
        root / "argument-exposure.json"
    ) or screen["proposal_sha256"] != file_hash(root / "argument-screen.jsonl"):
        raise ValueError("screen changed")
    for f, h in proof["hashes"].items():
        if file_hash((src if f.endswith(".npy") else root) / f) != h:
            raise ValueError(f)
    data, tokens = compact(
        np.load(src / "rows.npy", "r"),
        np.load(src / "tokens.suffix.npy", "r"),
        list(rows(root / "argument-screen.jsonl")),
        list(rows(root / "argument-exposure.jsonl")),
    )
    if len(data) != screen["rows"] or int(data[:, 7].sum()) != screen["labels"]:
        raise ValueError("counts")
    publish(
        root,
        final,
        name,
        data,
        tokens,
        {"screen": file_hash(root / "argument-screen.json")},
    )


def publish(root, final, name, data, tokens, pins):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        (work / "semantic.jsonl").symlink_to((root / "semantic.jsonl").resolve())
        out = work / name
        out.mkdir()
        np.save(out / "rows.npy", data)
        np.save(out / "tokens.suffix.npy", tokens)
        admit.OUT = out
        if admit.scan():
            raise ValueError("overlap")
        loader.Q = work
        loader.PARENT = OUT
        loader.main()
        report = load(out / "loader.json")
        if report["checked"] != len(data):
            raise ValueError("loader")
        receipt = {
            "training_ready": False,
            "rows": len(data),
            "tokens": len(tokens),
            "labels": int(data[:, 7].sum()),
            "overlap": 0,
            **pins,
            "loader": file_hash(out / "loader.json"),
        }
        immutable(work / "receipt.json", receipt)
        if final.exists():
            if load(final / "receipt.json") != receipt or any(
                file_hash(final / name / f) != file_hash(out / f)
                for f in ("loader.json", "rows.npy", "tokens.suffix.npy")
            ):
                raise ValueError("screened output changed")
        else:
            work.rename(final)
        print(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
