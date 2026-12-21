"""Write a CPU qualification receipt without promoting or dispatching the candidate."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_qualify import loader
from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.census import BASE, LOG, OUT, V, load
from split_tokens import SplitTokens


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2))
    tmp.replace(path)


def main():
    if (OUT / "validated.json").exists():
        raise ValueError("existing receipt")
    SplitTokens(OUT)
    meta = read(OUT / "metadata.json")
    if (
        not (OUT / "tokens.base.npy").samefile(BASE / "tokens.base.npy")
        or sha(OUT / "removal-intervals.npy") != meta["removal_sha256"]
    ):
        raise ValueError("lineage")
    if sha(OUT / "chat_template.jinja") != sha(BASE / "chat_template.jinja"):
        raise ValueError("template")
    admit.OUT = OUT
    if admit.scan():
        raise ValueError("overlap")
    parent = read(BASE / "validated.json")
    epochs = read(V / "verified.json")
    ends = []
    total = 0
    for e, r in enumerate(epochs):
        info = read(V / f"packing-{e}.json")
        updates = load(V, f"updates-{e}")
        if (
            len(updates) != info["updates"]
            or updates[-1].tolist() != [r["rows"], r["tokens"] - r["rows"]]
            or (np.diff(updates, axis=0) <= 0).any()
        ):
            raise ValueError("packing")
        r.update(info)
        total += info["updates"]
        ends.append(total)
    loader.OUT = OUT
    loader.Q = V
    loader.main()
    flags = read(V / "audit.json")
    holds = load(V, "holds")
    changes = load(V, "changes")
    integrity = read(V / "integrity.json")
    if len(read(V / "schema-patches.json")) != len(read(V / "schemas.json")["invalid"]):
        raise ValueError("schema coverage")
    if (
        sum(integrity.values()) != len(changes)
        or read(V / "endings.json")["prefix_exceptions"]
    ):
        raise ValueError("boundary")
    if any(
        item["edited"] != r["edited_rows"]
        for item, r in zip(read(V / "loader.json"), epochs, strict=True)
    ):
        raise ValueError("loader coverage")
    ids = set(holds["k"])
    repaired = set(changes[:, 0])
    for i, u, k in map(json.loads, (V / "flags.jsonl").open()):
        record = flags[str(k)]
        if (
            record[:2] != [i, u]
            or (k in ids) != (record[-1] not in ("exact", "typed_repair"))
            or (k in repaired) != (record[-1] == "typed_repair")
        ):
            raise ValueError("decision")
    sources = [LOG / f"{s}.jsonl" for s in ("source-check", "additions")] + [
        LOG / "eligibility" / f"{s}.npy" for s in ("keys", "counts")
    ]
    sources.extend(
        [
            BASE / "validated.json",
            BASE.parent / "v6/SHA256SUMS",
            Path(meta["tokenizer_info"]["tokenizer_path"]),
            Path("scripts/tokenize_chat_template.py"),
            Path("tests/test_dfm16_v7.py"),
        ]
    )
    sources.extend(Path("scripts/dfm16_v7").glob("*.py"))
    sources.extend(p for p in V.iterdir() if p.suffix in (".npy", ".json", ".jsonl"))
    sources.extend(
        p
        for p in OUT.rglob("*")
        if p.is_file() and p.name not in ("tokens.base.npy", "metadata.json")
    )
    with ThreadPoolExecutor(10) as pool:
        hashes = dict(zip(sources, pool.map(sha, sources), strict=True))
    receipt = {
        "dataset": str(OUT),
        "parent": str(BASE),
        "policy": parent["policy"] + " plus v7 conversation holds",
        "epochs": epochs,
        "packing": parent["packing"],
        "updates": total,
        "epoch_ends": ends,
        "loader": read(V / "loader.json"),
        "audit_snapshot": sha(V / "flags.jsonl"),
        "audited": len(flags),
        "held": len(holds),
        "repaired_targets": integrity,
        "parent_qualification_sha256": meta["v6_qualification_sha256"],
        "physical_exclusions_sha256": meta["removal_sha256"],
        "source_caps": meta["source_caps"],
        "dfm15_intervals_sha256": parent["dfm15_intervals_sha256"],
        "extra_sample_exclusions_sha256": parent["extra_sample_exclusions_sha256"],
        "holds_sha256": sha(V / "holds.npy"),
        "changes_sha256": sha(V / "changes.npy"),
        "repaired": len(changes),
        "distributable": False,
        "scope": "CPU packing and frozen conversion cohort only",
        "training_ready": False,
    }
    meta.update(
        total_length=round(sum(r["tokens"] for r in epochs) / 3),
        review_policy_sha256=sha(V / "holds.npy"),
    )
    write(OUT / "validated.json", receipt)
    meta["qualification_sha256"] = sha(OUT / "validated.json")
    write(OUT / "metadata.json", meta)
    for p in (OUT / "metadata.json", OUT / "validated.json"):
        hashes[p] = sha(p)
    (V / "SHA256SUMS").write_text(
        "".join(f"{v}  {p}\n" for p, v in sorted(hashes.items()))
    )
    print(ends)


if __name__ == "__main__":
    main()
