"""Non-release rehearsal of the recovery-only delta against immutable v11."""

import argparse
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_v7 import build, verify
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v8 import loader
from scripts.dfm16_v8 import verify as checks
from scripts.dfm16_v9 import build as append
from scripts.dfm16_v12 import trial_inputs
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.unique import OUT as PARENT
from scripts.dfm16_v12.unique import P, load


def rehearse(stage, screened=False, math_screened=False, editorial=None):
    folder, trial_stage = trial_inputs.variant(stage, math_screened, editorial)
    screened = screened or math_screened or editorial is not None
    root = Q / stage
    if screened:
        root = root / folder
    report = read(root / "receipt.json")
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify as verify_editorial

        verify_editorial(root)
    elif math_screened:
        trial_inputs.verify_math(root, stage)
    elif screened and (
        report["screen"] != sha(root.parent / "argument-screen.json")
        or read(root.parent / "argument-screen.json")["exposure_sha256"]
        != sha(root.parent / "argument-exposure.json")
    ):
        raise ValueError("screen drift")
    if report["training_ready"] or report["overlap"]:
        raise ValueError("unqualified patch")
    work = root / "rehearsal"
    label = trial_stage + ("_screened" if screened else "")
    out = PARENT.parent / f"sampled_dfm16_v12_{label}_rehearsal"
    if out.exists() or work.exists():
        raise ValueError("use a fresh rehearsal")
    journal = root / "semantic.jsonl"
    n = sum(1 for _ in journal.open())
    if n != {"initial": 831258, "combined": 493980}[stage]:
        raise ValueError("journal coverage")
    source = root / f"patch-{n}"
    proof = read(source / "loader.json")
    if screened and report["loader"] != sha(source / "loader.json"):
        raise ValueError("loader drift")
    rows = load(source, "rows")
    if (
        len(rows) != proof["checked"]
        or len(rows) != report["rows"]
        or int(rows[:, 7].sum()) != report["labels"]
        or int(rows[:, 6:].sum()) != report["tokens"]
        or not np.isin(rows[:, 0], load(P, "holds")["k"]).all()
    ):
        raise ValueError("patch identity")
    work.mkdir()
    target = work / source.name
    target.mkdir()
    (work / "semantic.jsonl").symlink_to(journal.resolve())
    for name in ("rows.npy", "tokens.suffix.npy", "loader.json"):
        (target / name).symlink_to((source / name).resolve())
    write(
        target / "receipt.json",
        {
            "pending": 0,
            "parent": sha(PARENT / "validated.json"),
            "patch": sha(root / "receipt.json"),
            "training_ready": False,
        },
    )
    build.V = verify.V = checks.Q = loader.Q = append.Q = work
    build.OUT = verify.OUT = checks.OUT = loader.OUT = append.OUT = out
    checks.V = append.V8 = P
    checks.PARENT = append.PARENT = PARENT
    append.assemble()
    if read(out / "metadata.json")["training_ready"]:
        raise ValueError("training flag")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(build.epoch, range(3)))
        write(work / "verified.json", list(pool.map(checks.epoch, range(3))))
    loader.main()
    write(
        work / "arrays.json",
        {str(p.relative_to(out)): sha(p) for p in sorted(out.glob("epoch_*/*.npy"))},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("--screened", action="store_true")
    parser.add_argument("--math-screened", action="store_true")
    parser.add_argument("--editorial")
    args = parser.parse_args()
    rehearse(args.stage, args.screened, args.math_screened, args.editorial)
