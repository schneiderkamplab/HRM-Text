"""Bind independent readback and production-shape packing without qualifying a release."""

import argparse

import numpy as np

from dfm12.io import digest
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12 import trial_inputs
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.retained import BASE, OUT, load


def check_packing(info, updates, epoch):
    if (
        info["epoch"] != epoch["epoch"]
        or info["rows"] != epoch["rows"]
        or info["autoregressive_tokens"] != epoch["tokens"] - epoch["rows"]
        or info["tail_microbatches"] != (info["microbatches"] - 1) % 2 + 1
        or info["updates"] != (info["microbatches"] + 1) // 2
        or updates.shape != (info["updates"], 2)
        or not len(updates)
        or list(updates[-1]) != [info["rows"], info["autoregressive_tokens"]]
        or np.any(updates[0] <= 0)
        or np.any(updates[1:] <= updates[:-1])
    ):
        raise ValueError("packing")


def main(stage, version, boxed=None, math_screened=False, editorial=None):
    folder, trial_stage = trial_inputs.variant(stage, math_screened, editorial)
    tag = version if not boxed else f"{version}_boxed_{boxed}"
    path = BASE.parent / f"sampled_dfm16_v12_{trial_stage}_{tag}_trial"
    root = Q / stage / folder
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify as verify_editorial

        verify_editorial(root)
    elif math_screened:
        trial_inputs.verify_math(root, stage)
    audit = root / f"trial-{tag}"
    source = root / "rehearsal"
    trial = read(audit / "trial.json")
    independent = read(audit / "readback.json")
    proposal = OUT / f"exclusions-{version}.json"
    patch = root / ("patch-831258" if stage == "initial" else "patch-493980")
    if (
        trial["training_ready"]
        or independent["training_ready"]
        or read(path / "metadata.json")["training_ready"]
        or (path / "validated.json").exists()
        or trial["exclusions"] != sha(proposal)
        or independent["proposal"] != digest(read(proposal))
        or independent["proposal"][:16] != version
        or independent["patch"] != sha(patch / "rows.npy")
        or trial["loader"] != sha(audit / "loader.json")
        or trial["parent"] != sha(source / "arrays.json")
    ):
        raise ValueError("trial evidence")
    if trial["arrays"] != {
        str(f.relative_to(path)): sha(f) for f in path.glob("epoch_*/*")
    }:
        raise ValueError("trial index drift")
    receipts = [audit / name for name in ("trial.json", "readback.json", "loader.json")]
    supplemental = {}
    proof = read(proposal)
    if "residual_sha256" in proof:
        from scripts.dfm16_v12.residual_inventory import verify

        supplemental["synthetic_removals"] = verify(path, proof)
    verified = []
    for e, epoch, check, loader, prior in zip(
        range(3),
        trial["epochs"],
        independent["epochs"],
        read(audit / "loader.json"),
        read(source / "loader.json"),
        strict=True,
    ):
        if (
            epoch != read(path / f"epoch_{e}" / "review.json")
            or any(r["epoch"] != e for r in (epoch, check, loader, prior))
            or check["rows"] != epoch["rows"]
            or check["excluded"] != epoch["retained_excluded"]
            or check["added"] != read(root / "receipt.json")["rows"]
            or not loader["packed_rows"]
            or loader["checked"] != loader["suffix_draws"]
            or check.get("label_repairs", 0) != epoch.get("label_repairs", 0)
            or check.get("label_delta", 0) != epoch.get("label_delta", 0)
            or loader["checked"] != prior["checked"] + epoch.get("label_repairs", 0)
        ):
            raise ValueError("epoch evidence")
        packing = audit / f"packing-{e}.json"
        info = read(packing)
        check_packing(info, load(audit, f"updates-{e}"), epoch)
        receipts.extend([packing, audit / f"updates-{e}.npy"])
        verified.append(
            {
                "rows": check["rows"],
                "checked": loader["checked"],
                "updates": info["updates"],
                "tokens": epoch["tokens"],
                "labels": epoch["response_tokens"],
            }
        )
    immutable(
        audit / "checked.json",
        {
            "training_ready": False,
            "epochs": verified,
            **supplemental,
            "hashes": {f.name: sha(f) for f in receipts},
        },
    )
    print(verified)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("version")
    parser.add_argument("--boxed")
    parser.add_argument("--math-screened", action="store_true")
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.version, args.boxed, args.math_screened, args.editorial)
