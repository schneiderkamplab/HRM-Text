"""Seal local data verification only. No training promotion."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.census import OUT as PARENT
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v8.recover import OUT, Q


def main():
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    meta = read(OUT / "metadata.json")
    parent = read(PARENT / "validated.json")
    if (
        sha(PARENT / "validated.json")
        != read(PARENT / "metadata.json")["qualification_sha256"]
    ):
        raise ValueError("parent")
    integrity = read(Q / "integrity.json")
    epochs = read(Q / "verified.json")
    reports = read(Q / "loader.json")
    ends = []
    total = 0
    for e, (info, check) in enumerate(zip(epochs, reports, strict=True)):
        pack = read(Q / f"packing-{e}.json")
        updates = load(Q, f"updates-{e}")
        if (
            len(updates) != pack["updates"]
            or (np.diff(updates, axis=0) <= 0).any()
            or updates[-1].tolist() != [info["rows"], info["tokens"] - info["rows"]]
            or pack["rows"] != info["rows"]
            or pack["autoregressive_tokens"] != updates[-1, 1]
        ):
            raise ValueError("packing")
        if (
            check["epoch"] != e
            or check["suffix_draws"] != info["edited_rows"]
            or check["checked"] != info["edited_rows"] + check["unchanged_recovered"]
            or check["unchanged_recovered"]
            + info["repaired"]
            - parent["epochs"][e]["repaired"]
            != info["recovered_draws"]
        ):
            raise ValueError("draw coverage")
        info.update(pack)
        total += pack["updates"]
        ends.append(total)
    if len(epochs) != 3 or meta["training_ready"] or not meta["qualification_required"]:
        raise ValueError("gate")
    if (
        sha(OUT / "chat_template.jinja") != sha(PARENT / "chat_template.jinja")
        or sha(OUT / "removal-intervals.npy") != parent["physical_exclusions_sha256"]
    ):
        raise ValueError("lineage")
    receipt = {
        "dataset": str(OUT),
        "parent": str(PARENT),
        "parent_qualification_sha256": sha(PARENT / "validated.json"),
        "draw_parent": str(BASE),
        "policy": "v7 plus verified conversation prefixes and typed source repairs",
        "epochs": epochs,
        "packing": parent["packing"],
        "epoch_ends": ends,
        "updates": total,
        "loader": reports,
        "integrity": integrity,
        "bundle_audit": read(Q / "bundles.json"),
        "holds_sha256": sha(Q / "holds.npy"),
        "changes_sha256": sha(Q / "changes.npy"),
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
    files = [
        V / "SHA256SUMS",
        PARENT / "validated.json",
        LOG / "eligibility/keys.npy",
        LOG / "eligibility/counts.npy",
        Path("tests/test_dfm16_v8.py"),
    ]
    files.extend(Path("scripts/dfm16_v8").glob("*.py"))
    files.extend(
        p for p in Q.rglob("*") if p.suffix in (".npy", ".json", ".jsonl", ".bin")
    )
    files.extend(
        p
        for p in OUT.rglob("*")
        if p.is_file() and p.name not in ("tokens.base.npy", "metadata.json")
    )
    with ThreadPoolExecutor(12) as pool:
        hashes = dict(zip(files, pool.map(sha, files), strict=True))
    write(OUT / "validated.json", receipt)
    meta.update(
        review_parent=str(PARENT),
        review_policy_sha256=receipt["holds_sha256"],
        total_length=round(sum(r["tokens"] for r in epochs) / 3),
        qualification_sha256=sha(OUT / "validated.json"),
    )
    write(OUT / "metadata.json", meta)
    for name in ("metadata.json", "validated.json"):
        hashes[OUT / name] = sha(OUT / name)
    (Q / "SHA256SUMS").write_text(
        "".join(f"{v}  {p}\n" for p, v in sorted(hashes.items()))
    )
    print(ends)


if __name__ == "__main__":
    main()
