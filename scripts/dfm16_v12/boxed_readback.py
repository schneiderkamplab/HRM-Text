"""Verify final label substitution and read every repacked draw with the CPU loader."""

import argparse
import tempfile
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import file_hash, load
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v9 import loader
from scripts.dfm16_v12.silo_boxed import BASE, CONTRACTS, OUT, TOKENIZER
from scripts.dfm16_v12.silo_contracts import classify


def exact_change(prompt, old, new):
    kind = classify(prompt, old)
    if kind in ("plain_translated", "mixed_translated", "other_boxed_translated"):
        line = (
            old.rsplit("<channel|>", 1)[-1]
            .removesuffix("<turn|>\n")
            .rstrip()
            .split("\n")[-1]
            .strip()
        )
        head, sep, tail = old.rpartition(line)
        label = "Final Answer" if kind == "mixed_translated" else "Answer"
        if (
            not sep
            or tail.strip() != "<turn|>"
            or head + label + line[line.index(":") :] + tail != new
        ):
            raise ValueError("contract replacement")
        return
    rules = [(a, b) for _, cue, a, b in CONTRACTS if cue in prompt]
    if len(rules) != 1:
        raise ValueError("ambiguous request")
    source, target = rules[0]
    line = (
        old.rsplit("<channel|>", 1)[-1]
        .removesuffix("<turn|>\n")
        .rstrip()
        .split("\n")[-1]
        .strip()
    )
    if target == "Final Answer:":
        for label in ("Loppuvastaus:", "Lopputulos:"):
            if line.startswith(label + " "):
                source = label
    prefix, sep, box = old.rpartition(source + r" \boxed{")
    body = box.removesuffix("<turn|>\n").rstrip()
    if (
        not sep
        or not box.endswith("<turn|>\n")
        or not body.endswith("}")
        or "\n" in body
        or "<channel|>" in box
        or new != prefix + target + r" \boxed{" + box
    ):
        raise ValueError("unrelated change")


def main(version, alternate=False, expanded=False, contracts=False):
    suffix_name = (
        "-contracts"
        if contracts
        else "-expanded"
        if expanded
        else "-alternate"
        if alternate
        else ""
    )
    path = OUT / f"boxed-patch-{version}{suffix_name}"
    report = load(path / "receipt.json")
    if report["training_ready"] or report["overlaps"]:
        raise ValueError("patch holds")
    for name, value in report["hashes"].items():
        if file_hash((path if name.endswith(".npy") else OUT) / name) != value:
            raise ValueError(name)
    data = np.load(path / "rows.npy", "r")
    new = np.load(path / "tokens.suffix.npy", "r")
    base = np.load(BASE / "tokens.base.npy", "r")
    tok = Tokenizer.from_file(str(TOKENIZER))

    def decode(v):
        return tok.decode(v.tolist(), skip_special_tokens=False)

    cursor = 0
    for a, b, x, y, start, n, m in data[:, :7]:
        if (
            cursor != start
            or n != b
            or not np.array_equal(base[a : a + b], new[start : start + n])
        ):
            raise ValueError("prompt")
        exact_change(
            decode(base[a : a + b]),
            decode(base[x : x + y]),
            decode(new[start + n : start + n + m]),
        )
        cursor += int(n + m)
    if (
        cursor != len(new)
        or len(data) != sum(report["counts"].values())
        or int(data[:, 6].sum()) != report["labels"]
    ):
        raise ValueError("counts")
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        root = Path(tmp)
        (root / "semantic.jsonl").touch()
        patch = root / "patch-0"
        patch.mkdir()
        (patch / "tokens.suffix.npy").symlink_to((path / "tokens.suffix.npy").resolve())
        np.save(
            patch / "rows.npy", np.column_stack((np.arange(len(data)), data[:, :7]))
        )
        loader.Q = root
        loader.PARENT = BASE
        loader.main()
        proof = load(patch / "loader.json")
        if (
            proof["checked"] != len(data)
            or proof["tokens_sha256"] != report["hashes"]["tokens.suffix.npy"]
        ):
            raise ValueError("loader")
        immutable(
            path / "readback.json",
            {
                "training_ready": False,
                "receipt": file_hash(path / "receipt.json"),
                "loader": proof,
            },
        )
        print(proof)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--alternate", action="store_true")
    group.add_argument("--expanded", action="store_true")
    group.add_argument("--contracts", action="store_true")
    args = parser.parse_args()
    main(args.version, args.alternate, args.expanded, args.contracts)
