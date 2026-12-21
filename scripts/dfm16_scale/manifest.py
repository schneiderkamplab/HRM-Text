"""Pin a local, training-disabled release candidate and its audit evidence."""

import argparse
from pathlib import Path

from dfm12.io import file_hash, load
from scripts.dfm16_scale.gaps import OUT as STRUCTURED
from scripts.dfm16_scale.generate import PRIOR, ROOT
from scripts.dfm16_scale.patch import AUDIT, BASE, DEST, OUT, T
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.manifest import encode

FILE = AUDIT / "manifest.json"


def collect():
    parent = BASE / "v13/expansion-checksums.json"
    if (
        file_hash(parent)
        != "22d13fb10cbdea360c8067f086883682fc2fe8f9ca71716382df505b1ebab3dc"
    ):
        raise ValueError("parent")
    proof = load(AUDIT / "checked.json")
    if (
        len(proof["epochs"]) != 3
        or proof["trial"] != file_hash(AUDIT / "trial.json")
        or any(
            d[k] is not False
            for d in (proof, load(DEST / "metadata.json"))
            for k in ("training_ready", "distribution_ready")
        )
    ):
        raise ValueError("trial")
    files = {
        parent,
        Path("tests/test_dfm16_scale.py"),
        Path("tests/test_dfm16_growth.py"),
    }
    for folder in (
        DEST,
        AUDIT,
        OUT,
        PRIOR,
        ROOT,
        STRUCTURED,
        Path("scripts/dfm16_scale"),
        Path("scripts/dfm16_growth"),
    ):
        for p in folder.rglob("*"):
            if p.is_symlink():
                if p.parent != DEST or not p.samefile(T / p.name):
                    raise ValueError(p)
            elif (
                p.is_file()
                and p != FILE
                and p.name != "finish"
                and p.suffix != ".log"
                and "__pycache__" not in p.parts
            ):
                files.add(p)
    return sorted(files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    paths = collect()
    content = {
        "training_ready": False,
        "distribution_ready": False,
        "files": encode(paths).splitlines(),
    }
    if not args.verify:
        immutable(FILE, content)
    if load(FILE) != content:
        raise ValueError("manifest")
    print(len(paths), file_hash(FILE))


if __name__ == "__main__":
    main()
