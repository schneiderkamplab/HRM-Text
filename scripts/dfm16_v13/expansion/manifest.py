"""Checksum the trial outputs, review evidence and code against a frozen parent."""

import argparse
from pathlib import Path

from dfm12.io import file_hash, load
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.manifest import MANIFEST, encode
from scripts.dfm16_v13.expansion.writers import ROOT

FILE = ROOT / "expansion-checksums.json"


def collect():
    if (
        file_hash(MANIFEST)
        != "b671596bb90368b1e4812234c81e589ef5b6e7a2b76dd139e9cc110a0343d7fc"
    ):
        raise ValueError("parent manifest")
    paths = {MANIFEST, *Path("tests").glob("test_dfm16_v13*.py")}
    folders = [Path("scripts/dfm16_v13"), ROOT]
    context = load(ROOT / "numbers-02/context-report.json")
    if context["automatic_removals"] or sum(context["counts"].values()) != 5090:
        raise ValueError("review coverage")
    for number in ("01", "02"):
        folder = ROOT.parent / f"sampled_dfm16_v13_trial{number}"
        audit = ROOT / f"trial-{number}"
        proof = load(audit / "checked.json")
        if (
            proof["trial"] != file_hash(audit / "trial.json")
            or len(proof["epochs"]) != 3
            or proof["remaining_tools"] != 931762
            or any(
                r[k] is not False
                for r in (proof, load(folder / "metadata.json"))
                for k in ("training_ready", "distribution_ready")
            )
        ):
            raise ValueError("trial receipt")
        folders.append(folder)
    for folder in folders:
        for p in folder.rglob("*"):
            if p.is_symlink():
                if p.name == "semantic.jsonl" and p.samefile(
                    ROOT.parent / "v12/quality/reviews.jsonl"
                ):
                    paths.add(p)
                    continue
                if p.parent not in folders[2:] or not p.samefile(
                    ROOT.parent / "sampled_dfm16_v12" / p.name
                ):
                    raise ValueError(p)
            elif p.is_file() and p != FILE and "__pycache__" not in p.parts:
                paths.add(p)
    return sorted(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    paths = collect()
    report = {
        "training_ready": False,
        "distribution_ready": False,
        "sha256": encode(paths).splitlines(),
    }
    if not parser.parse_args().verify:
        immutable(FILE, report)
    if load(FILE) != report:
        raise ValueError("coverage or digest drift")
    print(len(paths), file_hash(FILE))


if __name__ == "__main__":
    main()
