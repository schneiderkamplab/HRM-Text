"""Seal a local, training-disabled v12 candidate after full CPU readback."""

import argparse
import hashlib
import tempfile
from pathlib import Path

import numpy as np

from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v12 import label_overlay, story_final, story_loader, story_proof15
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.qualification import check_gate, verify_epochs
from scripts.dfm16_v12.retained import BASE, OUT, load
from scripts.dfm16_v12.reviewed_tools import NAME, PATCH
from scripts.dfm16_v12.story_trial import EDITION, ROOT, VERSION, paths
from scripts.dfm16_v12.unique import P

DEST = BASE.parent / "sampled_dfm16_v12"
TOOLS = Q / "combined" / NAME
WORK = TOOLS / "rehearsal"


def partition(held, remaining, changes, updated, rows, cut):
    ids = rows[:, 0]
    recovered = np.isin(held["k"], ids)
    start = cut + rows[:, 5]
    added = np.column_stack(
        [rows[:, :5], start, rows[:, 6], start + rows[:, 6], rows[:, 7]]
    )
    if (
        len(set(ids.tolist())) != len(rows)
        or not np.array_equal(np.sort(held["k"][recovered]), np.sort(ids))
        or not np.array_equal(held[~recovered], remaining)
        or not np.array_equal(updated[: len(changes)], changes)
        or not np.array_equal(updated[len(changes) :], added)
    ):
        raise ValueError("tool partition")


def verify_delta(prior, audit, out):
    lineage = read(Q.parent / "lineage-01.json")
    parts = read(out / "tokens.parts.json")
    parent = read(BASE / "validated.json")
    if (
        sha(BASE / "validated.json") != lineage["parent"]
        or sha(out / "token-blocks.json") != lineage["block_index"]
        or sha(out / "removal-intervals.npy") != lineage["policy"]
        or not (out / "tokens.base.npy").samefile(BASE / "tokens.base.npy")
        or parts["base_length"] != lineage["tokens"]
        or sha(out / "chat_template.jinja") != sha(BASE / "chat_template.jinja")
        or sha(P / "holds.npy") != parent["holds_sha256"]
        or sha(P / "changes.npy") != parent["changes_sha256"]
    ):
        raise ValueError("v11 parent")
    old = load(BASE, "tokens.suffix")
    rows = load(TOOLS / PATCH, "rows")
    patch = load(TOOLS / PATCH, "tokens.suffix")
    cut = len(old) + lineage["tokens"]
    partition(
        load(P, "holds"),
        load(WORK, "holds"),
        load(P, "changes"),
        load(WORK, "changes"),
        rows,
        cut,
    )
    version, boxed = VERSION.split("_boxed_")
    labels, repairs, pin = label_overlay.inputs(boxed, version)
    labels[:, 4] += cut + len(patch)
    if (
        not np.array_equal(labels, load(prior, "labels"))
        or pin != read(prior / "labels.json")["union"]
        or read(prior / "trial.json")["exclusions"]
        != sha(OUT / f"exclusions-{version}.json")
        or not np.array_equal(load(audit, "recovered"), load(WORK, "recovered"))
    ):
        raise ValueError("delta provenance")
    story_proof15.main()
    story_final.main()
    stories, _ = story_loader.main(EDITION)
    suffix = load(out, "tokens.suffix")
    offset = 0
    for segment in (old, patch, repairs, stories):
        if not np.array_equal(suffix[offset : offset + len(segment)], segment):
            raise ValueError("suffix segment")
        offset += len(segment)
    if (
        offset != len(suffix)
        or offset != parts["suffix_length"]
        or hashlib.sha256(suffix).hexdigest() != parts["suffix_sha256"]
    ):
        raise ValueError("suffix identity")
    return lineage, parent


def evidence():
    prior, _, audit, out = paths("combined", NAME)
    epochs, ends = verify_epochs(prior, audit, out)
    lineage, parent = verify_delta(prior, audit, out)
    version = VERSION.split("_boxed_")[0]
    excluded = read(OUT / f"exclusions-{version}.json")["epochs"]
    for e, epoch in enumerate(epochs):
        base = parent["epochs"][e]
        if (
            epoch["rows"] != base["rows"] + 171 - 73199 + 133
            or epoch["tokens"]
            != base["tokens"]
            + 163973
            + 29871
            + epoch["label_delta"]
            - excluded[e]["tokens"]
            or epoch["response_tokens"]
            != base["response_tokens"]
            + 14774
            + 11851
            + epoch["label_delta"]
            - excluded[e]["labels"]
        ):
            raise ValueError("draw accounting")
    receipt = {
        "dataset": str(DEST),
        "parent": str(BASE),
        "parent_qualification_sha256": lineage["parent"],
        "draw_parent": parent["draw_parent"],
        "policy": "v11 with individually cleared tool targets, retained exclusions, label repairs and bilingual stories",
        "epochs": epochs,
        "packing": parent["packing"],
        "epoch_ends": ends,
        "updates": ends[-1],
        "loader": read(audit / "loader.json"),
        "physical_verification": lineage,
        "trial_sha256": sha(audit / "checked.json"),
        "prior_sha256": sha(prior / "checked.json"),
        "holds_sha256": sha(WORK / "holds.npy"),
        "changes_sha256": sha(WORK / "changes.npy"),
        "tool_review": read(TOOLS / "receipt.json"),
        "story_review": sha(ROOT / f"{EDITION}-proof.json"),
        "story_editorial": sha(ROOT / f"{EDITION}-final.json"),
        "label_overlay": read(prior / "labels.json"),
        "exclusions": read(prior / "trial.json")["exclusions"],
        "training_ready": False,
        "distributable": False,
    }
    for k in (
        "dfm15_intervals_sha256",
        "physical_exclusions_sha256",
        "extra_sample_exclusions_sha256",
        "source_caps",
    ):
        receipt[k] = parent[k]
    files = {
        p.relative_to(out): p
        for p in [*out.glob("*.*"), *out.glob("epoch_*/*")]
        if p.is_file() and p.name != "metadata.json"
    }
    hashes = read(audit / "checked.json")["hashes"]
    receipt["files"] = {
        str(k): hashes[str(p)] for k, p in files.items() if k.name != "tokens.base.npy"
    }
    meta = read(out / "metadata.json")
    meta["tokenizer_info"]["chat_template_path"] = str(
        DEST.resolve() / "chat_template.jinja"
    )
    meta.update(
        review_parent=str(BASE),
        review_policy_sha256=receipt["holds_sha256"],
        index_parent=str(out),
        qualification_required=True,
        training_ready=False,
    )
    return files, receipt, meta


def verify(folder, files, receipt, meta):
    if read(folder / "validated.json") != receipt or read(
        folder / "metadata.json"
    ) != meta | {"qualification_sha256": sha(folder / "validated.json")}:
        raise ValueError("candidate receipt")
    if {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()} != set(
        files
    ) | {Path("metadata.json"), Path("validated.json")}:
        raise ValueError("candidate inventory")
    for rel, path in files.items():
        if not (folder / rel).samefile(path):
            raise ValueError(rel)
    check_gate(folder)


def main(replay):
    if not replay and DEST.exists():
        raise ValueError("frozen candidate")
    files, receipt, meta = evidence()
    if not replay:
        with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
            stage = Path(tmp) / DEST.name
            stage.mkdir()
            for rel, path in files.items():
                dest = stage / rel
                dest.parent.mkdir(exist_ok=True)
                dest.symlink_to(path.resolve())
            write(stage / "validated.json", receipt)
            write(
                stage / "metadata.json",
                meta | {"qualification_sha256": sha(stage / "validated.json")},
            )
            verify(stage, files, receipt, meta)
            if DEST.exists():
                raise ValueError("concurrent candidate")
            stage.rename(DEST)
    verify(DEST, files, receipt, meta)
    print(DEST, receipt["epoch_ends"], sha(DEST / "validated.json"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    main(parser.parse_args().replay)
