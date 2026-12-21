"""Publish local data readiness after v6-specific checks. Never dispatch training."""

import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_qualify.pack import ACC, CAP, WORLD
from scripts.dfm16_v6.admit import scan
from scripts.dfm16_v6.compact import (
    FLOOR,
    OUT,
    PIN,
    V5,
    Q,
    V,
    digest,
    guard,
    load,
    policy,
)
from scripts.dfm16_v6.qualify import storage


def read(name):
    return json.loads((V / (name + ".json")).read_text())


def verify_floor(bounds):
    # Every old interval is contained within a single new physical removal interval.
    for original in (
        load(FLOOR, "removal-intervals"),
        load(Q, "bounds"),
        load(FLOOR, "agreement-intervals"),
    ):
        indices = bounds[:, 0].searchsorted(original[:, 0], "right") - 1
        if (indices < 0).any() or np.any(bounds[indices, 1] < original[:, 1]):
            raise ValueError("weaker policy")
    if len(load(FLOOR, "agreement-intervals")) == 0:
        raise ValueError("agreement")


def finalize():
    storage()
    verify_floor(policy())
    if scan():
        raise ValueError("suffix exposure")
    metadata = json.loads((OUT / "metadata.json").read_text())
    if metadata["training_ready"] or metadata["removal_sha256"] != digest(
        OUT / "removal-intervals.npy"
    ):
        raise ValueError("policy identity")
    parent = json.loads((V5 / "validated.json").read_text())
    config = {
        "batch_max_length": CAP,
        "num_replicas": WORLD,
        "gradient_accumulation_steps": ACC,
        "global_batch_size": CAP * WORLD * ACC,
        "target_only": True,
        "preserve_epoch_tail": True,
        "drop_last_batch": False,
    }
    if config != parent["packing"]:
        raise ValueError("packing")
    stats = read("balance")
    no, yes, co = np.sum(list(stats["families"].values()), axis=0).tolist()
    if (
        no != yes
        or co != 2 * yes
        or stats["unique_negative"] + yes != read("exact")["unique_pairs"]
    ):
        raise ValueError("pair count")
    if (
        sum(r["unique_extra"] for r in read("rotation").values())
        != stats["unique_negative"] - no
    ):
        raise ValueError("rotation")
    lineage = read("lineage")
    admission = read("admission")
    if any(lineage["counts"][key] != n for key, n in admission["cases"].items()):
        raise ValueError("recovery")
    epochs = read("verified")
    checks = read("loader")
    if len(epochs) != 3 or len(checks) != 3:
        raise ValueError("coverage")
    ends = []
    total = 0
    agreements = json.loads((FLOOR / "agreement-caps.json").read_text())[
        "excluded_original_source_ranges"
    ]
    if len(agreements) != 47:
        raise ValueError("source caps")
    for e, v in enumerate(epochs):
        with (OUT / f"epoch_{e}" / "inventory.csv").open() as f:
            table = list(csv.DictReader(f))
        sources = {(r["stage"], r["response_source"]): int(r["rows"]) for r in table}
        if sum(sources.values()) != v["rows"] or any(
            sources.get((r["stage"], r["source"]), 0) for r in agreements
        ):
            raise ValueError("agreement exposure")
        if (
            sum(
                n
                for (_, k), n in sources.items()
                if k.startswith("dfm12-multilingual-synthetic-")
            )
            != lineage["counts"]["targets"]
        ):
            raise ValueError("synthetic inventory")
        if sum(1 for r in table if r["repeat"] and int(r["rows"])) != 165:
            raise ValueError("addition coverage")
        p = read(f"packing-{e}")
        u = load(V, f"updates-{e}")
        if (
            checks[e]["epoch"] != e
            or checks[e]["edited"] != v["edited_rows"]
            or v["epoch"] != e
            or p["epoch"] != e
        ):
            raise ValueError("loader")
        if (
            p["rows"] != v["rows"]
            or p["autoregressive_tokens"] != v["tokens"] - v["rows"]
            or len(u) != p["updates"]
            or u[-1].tolist() != [p["rows"], p["autoregressive_tokens"]]
            or (np.diff(u, axis=0) <= 0).any()
        ):
            raise ValueError("census")
        v.update(p)
        total += p["updates"]
        ends.append(total)
    receipt = {
        "dataset": str(OUT),
        "parent": str(V5),
        "policy": "combined_20_no_agreement_sources_plus_v5_and_dala",
        "dfm15_intervals_sha256": PIN,
        "physical_exclusions_sha256": metadata["removal_sha256"],
        "extra_sample_exclusions_sha256": digest(V / "strict.npy"),
        "source_caps": metadata["source_caps"],
        "epochs": epochs,
        "packing": config,
        "updates": total,
        "epoch_ends": ends,
        "suggested_eval_steps": sorted(set(ends) | set(range(50000, total, 50000))),
        "dala": {
            "no": no,
            "yes": yes,
            "corrections": co,
            "unique_negatives": stats["unique_negative"],
        },
        "synthetic": lineage,
        "distributable": False,
    }
    metadata["tokenizer_info"]["chat_template_path"] = str(
        (OUT / "chat_template.jinja").resolve()
    )
    metadata.update(training_ready=True, qualification_required=False)
    files = [
        Path("dataset_new.py"),
        Path("multipack_sampler.py"),
        Path("split_tokens.py"),
        Path("tests/test_dfm16_v6.py"),
        Q / "SHA256SUMS",
        FLOOR / "validated.json",
        FLOOR / "agreement-caps.json",
        FLOOR / "agreement-intervals.npy",
        FLOOR / "removal-intervals.npy",
        Path("scripts/dfm15_audit/build_decontaminated.py"),
        Path("scripts/dfm16_pairs/exact.py"),
    ]
    files.extend(Path("scripts/dfm16_v6").glob("*.py"))
    files.extend(p for p in V.iterdir() if p.suffix in (".npy", ".json", ".jsonl"))
    files.extend(
        p
        for p in OUT.rglob("*")
        if p.is_file()
        and p.name not in ("tokens.base.npy", "validated.json", "metadata.json")
    )
    files = sorted(files)
    with ThreadPoolExecutor(12) as pool:
        sums = list(pool.map(digest, files))
    records = dict(zip(files, sums, strict=True))
    for path, obj in [
        (OUT / "validated.json", receipt),
        (OUT / "metadata.json", metadata),
    ]:
        content = json.dumps(obj, indent=2).encode()
        h = hashlib.sha256(content).hexdigest()
        records[path] = h
        if path.name == "validated.json":
            metadata["qualification_sha256"] = h
        else:
            (V / "SHA256SUMS").write_text(
                "".join(f"{v}  {k}\n" for k, v in records.items())
            )
        temp = path.with_suffix(".tmp")
        temp.write_bytes(content)
        temp.replace(path)
    print(ends, total, flush=True)


if __name__ == "__main__":
    guard()
    finalize()
