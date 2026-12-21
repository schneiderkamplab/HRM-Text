"""Seal local data verification only. No training promotion."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_v7.census import BASE, LOG, load
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v9.judge import MODELS
from scripts.dfm16_v10.finish import outcomes
from scripts.dfm16_v11.build import delta
from scripts.dfm16_v11.exclude import exclusions, resolved_parent
from scripts.dfm16_v11.policy import admitted, dispositions
from scripts.dfm16_v11.screen import OUT, PARENT, Q, rows
from scripts.dfm16_v11.screen import P as V


def check_reviews():
    selected, decisions = admitted()
    if {str(k): v for k, v in decisions.items()} != read(
        Q / "decisions.json"
    ) or dispositions(decisions) != read(Q / "dispositions.json"):
        raise ValueError("review decisions")
    journal = list(rows(Q / "semantic.jsonl"))
    summary = read(Q / f"patch-{len(journal)}" / "receipt.json")
    patch = load(Q, "recovered")
    buf = load(OUT, "tokens.suffix")
    start = len(load(PARENT, "tokens.suffix"))
    seen = set()
    z = 0
    for i, row, j, _, k, u, p, t, ms, tools in selected:
        key = tuple(p), tuple(t)
        if key in seen:
            continue
        seen.add(key)
        if patch[z, :5].tolist() != [k, i, u, row, j] or not np.array_equal(
            buf[start : start + len(p) + len(t)], p + t
        ):
            raise ValueError("review span")
        z += 1
        start += len(p) + len(t)
    if (
        start != len(buf)
        or z != len(patch)
        or summary["rows"] != z
        or summary["pending"]
    ):
        raise ValueError("coverage")
    extra = exclusions()
    old = resolved_parent()
    if not np.all(np.isin(patch[:, 0], old["k"])) or not np.array_equal(
        np.concatenate([old[~np.isin(old["k"], patch[:, 0])], extra]), load(Q, "holds")
    ):
        raise ValueError("hold partition")
    return dict(
        models=MODELS,
        vote_counts=outcomes(journal),
        journal_sha256=sha(Q / "semantic.jsonl"),
        pair_requests=sum(1 for _ in rows(Q / "pair-review.jsonl")),
        semantic_requests=len(journal),
        **summary,
    )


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
    lineage = read(Q / "lineage.json")
    if (
        lineage["policy"] != sha(OUT / "removal-intervals.npy")
        or lineage["tokens"] != len(load(OUT, "tokens.base"))
        or lineage["manifests"]["v10-audit"] != sha(V / "SHA256SUMS")
    ):
        raise ValueError("physical provenance")
    if sorted(rows(LOG / "store-v1/required-errors.jsonl")) != sorted(
        rows(Q / "flags.jsonl")
    ):
        raise ValueError("ledger changed")
    integrity = read(Q / "integrity.json")
    review = check_reviews()
    if (
        review["vote_counts"].get("approved", 0) < review["approved"]
        or review["rows"] != integrity["recovered"]
    ):
        raise ValueError("decision totals")
    epochs = read(Q / "verified.json")
    reports = read(Q / "loader.json")
    ends = []
    total = 0
    for e, (info, check) in enumerate(zip(epochs, reports, strict=True)):
        previous = parent["epochs"][e]
        if (
            info["rows"] - previous["rows"],
            info["tokens"] - previous["tokens"],
            info["response_tokens"] - previous["response_tokens"],
        ) != tuple(
            np.array([review["rows"], review["tokens"], review["labels"]]) - delta(e)
        ):
            raise ValueError("epoch delta")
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
        "policy": "v10 plus multi-call evidence, prior history checks and reasoning delimiter exclusions",
        "epochs": epochs,
        "packing": parent["packing"],
        "epoch_ends": ends,
        "updates": total,
        "loader": reports,
        "integrity": integrity,
        "physical_verification": lineage,
        "semantic_review": review,
        "bundle_audit": read(Q / "screen.json"),
        "multi_call_controls": read(Q / "calibration.json"),
        "source_decisions": read(Q / "dispositions.json"),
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
        Path("tests/test_dfm16_v11.py"),
    ]
    files.extend(Path("scripts/dfm16_v11").glob("*.py"))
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
