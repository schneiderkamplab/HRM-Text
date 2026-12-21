"""Write and verify the checksum inventory for the local v12 sample and audit."""

import argparse
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12.finish import OUTPUTS
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.qualification import check_gate
from scripts.dfm16_v12.retained import BASE, OUT
from scripts.dfm16_v12.seal import DEST, TOOLS
from scripts.dfm16_v12.story_trial import ROOT
from scripts.dfm16_v12.unique import P

MANIFEST = Q.parent / "SHA256SUMS"


def collect():
    receipt = read(DEST / "validated.json")
    probe = read(TOOLS / "final-readback.json")
    check_gate(DEST)
    if (
        probe["qualification"] != sha(DEST / "validated.json")
        or read(DEST / "metadata.json")["qualification_sha256"]
        != probe["qualification"]
        or sha(P / "SHA256SUMS") != receipt["physical_verification"]["manifests"]["v11"]
        or receipt["training_ready"] is not False
        or receipt["distributable"] is not False
        or probe["training_ready"] is not False
        or len(probe["epochs"]) != 3
    ):
        raise ValueError("unverified local candidate")
    for e, (expected, actual) in enumerate(
        zip(receipt["epochs"], probe["epochs"], strict=True)
    ):
        if (
            actual["epoch"] != e
            or actual["rows"] != expected["rows"]
            or actual["tools"] != 171
            or actual["stories"] != 133
            or actual["removed"] != 73199
            or actual["labels_repaired"] != 95163
        ):
            raise ValueError("final readback coverage")
    paths = {
        P / "SHA256SUMS",
        BASE / "validated.json",
        Q.parent / "lineage-01.json",
        Path("dataset_new.py"),
        Path("multipack_sampler.py"),
        Path("scripts/dfm16_qualify/pack.py"),
        Path("scripts/dfm16_qualify/loader.py"),
    }
    paths.update(
        Q.parent / f
        for f in (
            *OUTPUTS,
            "assignment-reviews.jsonl",
            "bindings.jsonl",
            "bindings.json",
        )
    )
    paths.update(Path("tests").glob("test_dfm16_v12*.py"))
    for folder in (Path("scripts/dfm16_v12"), ROOT, OUT, TOOLS, DEST):
        paths.update(
            p
            for p in folder.rglob("*")
            if p.is_file()
            and p.suffix
            in (".py", ".tsv", ".json", ".jsonl", ".npy", ".csv", ".jinja", ".bin")
            and p.name != "tokens.base.npy"
        )
    for folder in (
        Q,
        TOOLS.parent,
        TOOLS.parent / "editorial-750-stubs12",
        TOOLS.parent / "delivery-screened-01",
    ):
        paths.update(
            p
            for p in folder.iterdir()
            if p.is_file() and p.suffix in (".json", ".jsonl")
        )
    return sorted(paths)


def encode(paths):
    with ThreadPoolExecutor(6) as pool:
        return "".join(
            f"{h}  {p}\n" for p, h in zip(paths, pool.map(sha, paths), strict=True)
        )


def main(verify):
    paths = collect()
    content = encode(paths)
    if not verify:
        with tempfile.NamedTemporaryFile(
            dir=MANIFEST.parent, mode="w", delete=False
        ) as tmp:
            tmp.write(content)
        try:
            os.link(tmp.name, MANIFEST)
        finally:
            Path(tmp.name).unlink()
    if MANIFEST.read_text() != content:
        raise ValueError("manifest coverage or digest drift")
    print(len(paths), sha(MANIFEST))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    main(parser.parse_args().verify)
