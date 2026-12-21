"""Limit development recovery to independently cleared, screened targets."""

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm16_v12 import editorial_inputs
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.screened_patch import compact, publish
from scripts.dfm16_v12.trial_inputs import verify_subset

PARENT = "editorial-750-stubs12"
NAME = "reviewed-tools-01"
PATCH = "patch-493980"


def select(ids, notes):
    clear = {n["id"] for n in notes if n["decision"] == "clear"}
    if len(set(ids)) != len(ids) or len({n["id"] for n in notes}) != len(notes):
        raise ValueError("duplicate identity")
    return [i for i, k in enumerate(ids) if k in clear]


def prepare(root, build=False):
    base = root.parent / PARENT
    editorial_inputs.verify(base)
    calibration = root.parent / "inspection-calibration-01.json"
    if (
        file_hash(calibration)
        != "26427d86fdac7740d2593e1498c959fe96ab4480e3401566fb7deb0697601a9e"
    ):
        raise ValueError("calibration drift")
    inspection = root.parent / "inspection-750.json"
    pins = {
        "parent": file_hash(base / "checked.json"),
        "inspection": file_hash(inspection),
        "calibration": file_hash(calibration),
    }
    data, tokens = [
        np.load(base / PATCH / f, "r") for f in ("rows.npy", "tokens.suffix.npy")
    ]
    ids = data[:, 0].tolist()
    keep = select(ids, load(inspection)["decisions"])
    if len(keep) != 171:
        raise ValueError("reviewed coverage")
    if build:
        indices = set(keep)
        selected, packed = compact(
            data,
            tokens,
            [{"patch_index": i, "id": ids[i]} for i in keep],
            [
                {
                    "id": k,
                    "exposure": "unflagged" if i in indices else "excluded",
                    "flagged_prefixes": [],
                }
                for i, k in enumerate(ids)
            ],
        )
        verify_subset(data, tokens, selected, packed, keep)
        publish(root.parent, root, PATCH, selected, packed, pins)
    receipt = load(root / "receipt.json")
    patch = root / PATCH
    loader = load(patch / "loader.json")
    selected, packed = [
        np.load(patch / f, "r") for f in ("rows.npy", "tokens.suffix.npy")
    ]
    if (
        any(receipt[k] != v for k, v in pins.items())
        or receipt["training_ready"]
        or receipt["overlap"]
        or receipt["rows"] != len(keep)
        or loader["checked"] != len(keep)
        or receipt["tokens"] != len(packed)
        or receipt["labels"] != int(selected[:, 7].sum())
        or receipt["loader"] != file_hash(patch / "loader.json")
        or loader["indices_sha256"] != file_hash(patch / "rows.npy")
        or loader["tokens_sha256"] != file_hash(patch / "tokens.suffix.npy")
    ):
        raise ValueError("reviewed patch drift")
    verify_subset(data, tokens, selected, packed, keep)


if __name__ == "__main__":
    prepare(Q / "combined" / NAME, build=True)
