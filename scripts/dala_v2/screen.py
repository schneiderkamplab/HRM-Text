"""Screen the complete DFM16 physical token backing for pinned val/test sentences."""

import argparse
import concurrent.futures
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

PINS = {
    "dala": "193c4519432fe971ba7811a1831c15e555d3a801",
    "dala_gen": "b0149c2b2768c06824f02a88eec1c5df5d00f4ad",
}
POOL = Path("data/sampled_dfm16_silo_finnish_v1_20261208")
OUT = Path("data/dfm16/dala-v2-holdout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, default=POOL)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    metadata = json.loads((args.pool / "metadata.json").read_text())
    tokenizer = Tokenizer.from_file(metadata["tokenizer_info"]["tokenizer_path"])
    provenance = {}
    files = []
    for dataset, revision in PINS.items():
        fields = ["text"] if dataset == "dala" else ["original", "corrupted"]
        for split in ["val", "test"]:
            path = Path(
                hf_hub_download(
                    "danish-foundation-models/" + dataset,
                    f"data/{split}-00000-of-00001.parquet",
                    repo_type="dataset",
                    revision=revision,
                )
            )
            rows = pq.read_table(path, columns=fields).to_pylist()
            files.append(
                dict(
                    dataset=dataset,
                    revision=revision,
                    split=split,
                    rows=len(rows),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                )
            )
            for i, row in enumerate(rows):
                for field in fields:
                    sentence = row[field].strip()
                    assert sentence
                    provenance.setdefault(sentence, []).append(
                        [dataset, split, i, field]
                    )
    sentences = list(provenance)
    patterns = {}
    for idx, sentence in enumerate(sentences):
        for prefix in ("", " "):
            tokens = tuple(
                tokenizer.encode(prefix + sentence, add_special_tokens=False).ids
            )
            assert len(tokens) >= 2
            patterns.setdefault(tokens, []).append(idx)
    backing = args.pool / "tokens.npy"
    tokens = np.load(backing, mmap_mode="r")
    assert tokens.dtype in (np.dtype("<u4"), np.dtype("<i4")) and tokens.ndim == 1
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "screen"
        subprocess.run(
            [
                "g++",
                "-O3",
                "-std=c++17",
                str(Path(__file__).with_name("screen.cpp")),
                "-o",
                exe,
            ],
            check=True,
        )
        words = Path(tmp) / "patterns"
        words.write_text("".join(" ".join(map(str, p)) + "\n" for p in patterns))
        keys = list(patterns)
        stride = 256 * 1024**2

        def scan(start):
            stop = min(start + stride, len(tokens))
            result = subprocess.check_output(
                [exe, words, backing, str(tokens.offset), str(start), str(stop)]
            )
            return [
                (int(a), int(b))
                for a, b in (line.split() for line in result.splitlines())
            ]

        hits = []
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            for batch in pool.map(scan, range(0, len(tokens), stride)):
                for offset, pattern in batch:
                    for idx in set(patterns[keys[pattern]]):
                        hits.append(
                            dict(offset=offset, references=provenance[sentences[idx]])
                        )
        report = dict(
            files=files,
            backing=str(backing),
            tokens=len(tokens),
            unique_sentences=len(sentences),
            token_patterns=len(keys),
            hits=hits,
        )
        temp = args.output / "result.tmp"
        temp.write_text(json.dumps(report, indent=2))
        temp.replace(args.output / "result.json")


if __name__ == "__main__":
    main()
