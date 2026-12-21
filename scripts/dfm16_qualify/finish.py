"""Bind local data qualification to verified receipts. Does not publish or launch a job."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.manifest import digest
from scripts.dfm16_qualify.build import OUT, D, Q, load
from scripts.dfm16_qualify.pack import ACC, CAP, WORLD


def read(name):
    return json.loads((Q / (name + ".json")).read_text())


def main():
    meta = json.loads((OUT / "metadata.json").read_text())
    if meta["training_ready"]:
        raise ValueError("frozen")
    if any(
        digest(Q / (k + ".npy")) != meta[k + "_sha256"] for k in ("withdraw", "bounds")
    ):
        raise ValueError("policy changed")
    if (
        read("provenance")["effective_keep_True"] != 875000
        or read("dialogues")["calls"] != 57172
        or (Q / "dialogues.jsonl").stat().st_size
    ):
        raise ValueError("export evidence")
    if read("prefix")["tokens"] != read("additions")["start"] or read("additions")[
        "tokens"
    ] + read("prefix")["tokens"] != len(load(OUT, "tokens.base")):
        raise ValueError("backing")
    epochs = read("verified")
    checks = read("loader")
    if len(epochs) != 3 or len(checks) != 3:
        raise ValueError("incomplete")
    ends = []
    total = 0
    for e, v in enumerate(epochs):
        p = read(f"packing-{e}")
        u = load(Q, f"updates-{e}")
        if (
            checks[e]["epoch"] != e
            or checks[e]["edited"] != v["edited_rows"]
            or v["epoch"] != e
            or p["epoch"] != e
            or v["max_raw"] > 4097
        ):
            raise ValueError(e)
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
    config = {
        "batch_max_length": CAP,
        "num_replicas": WORLD,
        "gradient_accumulation_steps": ACC,
        "global_batch_size": CAP * WORLD * ACC,
        "target_only": True,
        "preserve_epoch_tail": True,
        "drop_last_batch": False,
    }
    receipt = {
        "dataset": str(OUT),
        "epochs": epochs,
        "packing": config,
        "epoch_ends": ends,
        "updates": total,
        "suggested_eval_steps": sorted(set(ends) | set(range(50000, total, 50000))),
        "distributable": False,
    }
    (OUT / "validated.json").write_text(json.dumps(receipt, indent=2))
    meta.update(
        qualification_sha256=digest(OUT / "validated.json"),
        training_ready=True,
        qualification_required=False,
    )
    stage = OUT / "metadata.pending"
    stage.write_text(json.dumps(meta, indent=2))
    paths = [
        D / "SHA256SUMS",
        Path("dataset_new.py"),
        Path("multipack_sampler.py"),
        Path("split_tokens.py"),
        Path("tests/test_dfm16_qualify.py"),
    ]
    paths.extend(
        p for p in Path(__file__).parent.iterdir() if p.suffix in (".py", ".cc")
    )
    paths.extend(
        p for p in Q.iterdir() if p.suffix in (".npy", ".tsv", ".json", ".jsonl")
    )
    paths.extend(
        p
        for p in OUT.rglob("*")
        if p.is_file() and p.name not in ("tokens.base.npy", "metadata.json")
    )
    paths = sorted(
        p.resolve().relative_to(Path.cwd()) if p.is_absolute() else p for p in paths
    )
    with ThreadPoolExecutor(12) as pool:
        sums = list(pool.map(digest, paths))
    (Q / "SHA256SUMS").write_text(
        "".join(
            f"{h}  {OUT / 'metadata.json' if p == stage else p}\n"
            for p, h in zip(paths, sums, strict=True)
        )
    )
    stage.replace(OUT / "metadata.json")
    print(ends, total, flush=True)


if __name__ == "__main__":
    main()
