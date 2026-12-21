"""Reproject v6 draws using the v10 policy plus reviewed multi-round edits."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_v6.compact import FLOOR
from scripts.dfm16_v7 import build, verify
from scripts.dfm16_v7.census import LOG
from scripts.dfm16_v7.finish import read, write
from scripts.dfm16_v8 import loader
from scripts.dfm16_v8 import verify as checks
from scripts.dfm16_v9 import build as append
from scripts.dfm16_v11.exclude import exclusions, resolved_parent
from scripts.dfm16_v11.screen import OUT, PARENT, P, Q, load


def assemble():
    if (OUT / "metadata.json").exists():
        raise ValueError("existing sample")
    extra = load(Q, "additional")
    if not np.array_equal(extra, exclusions()):
        raise ValueError("exclusions")
    prior = np.concatenate([resolved_parent(), extra])
    ids = np.r_[prior["k"], load(P, "changes")[:, 0]]
    if len(np.unique(ids)) != len(ids):
        raise ValueError("identity overlap")
    # The append verifier expects a partition of the pre-recovery hold list.
    stage = Q / "before-recovery"
    stage.mkdir(exist_ok=True)
    np.save(stage / "holds.npy", prior)
    for name in ("changes.npy", "flags.jsonl"):
        if not (stage / name).exists():
            (stage / name).symlink_to((P / name).resolve())
        if not (stage / name).samefile(P / name):
            raise ValueError("lineage")
    append.V8 = checks.V = stage
    append.PARENT = PARENT
    append.OUT = OUT
    append.Q = Q
    append.assemble()


def delta(e):
    ids = load(Q, "additional")["k"]
    counts = load(LOG / "eligibility", "counts")[ids, e].astype("i8")
    _a, n, _x, y = load(LOG / "eligibility", "keys")[ids].T
    return np.array([counts.sum(), counts @ (n + y), counts @ y], dtype="i8")


def epoch(e):
    info = verify.verify(e)
    caps = read(FLOOR / "agreement-caps.json")["excluded_original_source_ranges"]
    with (OUT / f"epoch_{e}" / "inventory.csv").open() as f:
        table = {
            (r["stage"], r["response_source"]): int(r["rows"])
            for r in csv.DictReader(f)
        }
    if any(table.get((r["stage"], r["source"]), 0) for r in caps):
        raise ValueError("caps")
    old = read(PARENT / f"epoch_{e}" / "review.json")
    draws = int(
        load(LOG / "eligibility", "counts")[load(Q, "recovered")[:, 0], e].sum()
    )
    if old["rows"] + draws - delta(e)[0] != info["rows"]:
        raise ValueError("draw count")
    info.update(
        recovered_draws=draws,
        extra_removed=int(delta(e)[0]),
        token_delta=info["tokens"] - old["tokens"],
    )
    return info


if __name__ == "__main__":
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    build.V = verify.V = checks.Q = loader.Q = Q
    build.OUT = verify.OUT = checks.OUT = loader.OUT = OUT
    checks.PARENT = PARENT
    step = sys.argv[1]
    if step == "assemble":
        assemble()
    elif step == "verify":
        with ThreadPoolExecutor(3) as pool:
            write(Q / "verified.json", list(pool.map(epoch, range(3))))
    elif step == "loader":
        loader.main()
    else:
        build.epoch(int(step))
