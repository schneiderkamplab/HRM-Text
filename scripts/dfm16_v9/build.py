"""Reproject the frozen v8 draws after full, dual-model review of eligible pairs."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7 import build, verify
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v8 import loader
from scripts.dfm16_v8 import verify as checks
from scripts.dfm16_v8.recover import OUT as PARENT
from scripts.dfm16_v9.prepare import BASE, OUT, V8, Q, load


def assemble():
    if (OUT / "metadata.json").exists():
        raise ValueError("existing")
    path = Q / f"patch-{sum(1 for _ in (Q / 'semantic.jsonl').open())}"
    receipt = read(path / "receipt.json")
    proof = read(path / "loader.json")
    if receipt["pending"] or receipt["parent"] != sha(PARENT / "validated.json"):
        raise ValueError("unfinished or stale")
    if proof["tokens_sha256"] != sha(path / "tokens.suffix.npy") or proof[
        "indices_sha256"
    ] != sha(path / "rows.npy"):
        raise ValueError("patch")
    rows = load(path, "rows")
    if len(rows) != proof["checked"] or len(np.unique(rows[:, 0])) != len(rows):
        raise ValueError("coverage")
    OUT.mkdir(exist_ok=True)
    (Q / "parts").mkdir(exist_ok=True)
    old = load(PARENT, "tokens.suffix")
    patch = load(path, "tokens.suffix")
    out = np.lib.format.open_memmap(
        OUT / "tokens.suffix.npy",
        mode="w+",
        dtype="<i4",
        shape=(len(old) + len(patch),),
    )
    out[: len(old)] = old
    out[len(old) :] = patch
    del out
    admit.OUT = OUT
    if admit.scan():
        raise ValueError("overlap")
    patch.tofile(Q / "parts/0.bin")
    previous = load(V8, "changes")
    holds = load(V8, "holds")
    a, n, y = rows[:, 5:].T
    pos = a + len(old) + len(load(BASE, "tokens.base"))
    np.save(
        Q / "changes.npy",
        np.vstack([previous, np.column_stack([rows[:, :5], pos, n, pos + n, y])]),
    )
    np.save(Q / "holds.npy", holds[~np.isin(holds["k"], rows[:, 0])])
    np.save(
        Q / "recovered.npy",
        np.column_stack([rows[:, :5], np.zeros(len(rows), np.int64), a, n, y]),
    )
    shutil.copyfile(V8 / "flags.jsonl", Q / "flags.jsonl")
    build.setup()
    checks.inspect()


if __name__ == "__main__":
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    build.V = verify.V = checks.Q = loader.Q = Q
    build.OUT = verify.OUT = checks.OUT = loader.OUT = OUT
    checks.V = V8
    checks.PARENT = PARENT
    step = sys.argv[1]
    if step == "assemble":
        assemble()
    elif step == "verify":
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(checks.epoch, range(3)))
        write(Q / "verified.json", results)
    elif step == "loader":
        loader.main()
    else:
        build.epoch(int(step))
