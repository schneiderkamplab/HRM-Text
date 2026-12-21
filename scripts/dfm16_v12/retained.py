"""Sample actual retained v11 targets by source, reasoning, prompt cues and length."""

import csv
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_qualify.scan import TOKENIZER
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.residual import OUT, load

BASE = OUT.parents[1] / "sampled_dfm16_v11"
CUES = {
    "code": r"```|python|javascript|sql\b|kood",
    "math": r"\\frac|\d\s*[-+*/=]\s*\d|equation|laske\b",
    "summary": r"summari[sz]|summary|tiivist|yhteenveto",
    "translation": r"translat|käännä|käännös",
    "writing": r"write|rewrite|kirjoita|muotoile",
}


def bounds(stage, coords):
    folder = Path("data") / stage / "epoch_0"
    positions = load(folder, "addition_positions")
    x = load(folder, "resp_start")
    rng = np.random.default_rng(16000)
    if not np.array_equal(
        positions, np.sort(rng.choice(len(x), len(positions), replace=False))
    ):
        raise ValueError("addition positions")
    order = rng.permutation(len(positions))
    import json

    start = 0
    for r in json.loads((folder.parent / "additions.json").read_text()):
        end = start + r["sampled_rows"]
        if "UltraData" in r["repo_id"] or "silo-finnish" in r["repo_id"]:
            offsets = x[positions[(order >= start) & (order < end)]]
            yield (
                r["repo_id"],
                coords.project([int(offsets.min()), int(offsets.max()) + 1]),
            )
        start = end


def main():
    folder = BASE / "epoch_0"
    coords = Coordinates(BASE / "removal-intervals.npy")
    with (folder / "inventory.csv").open() as stream:
        counts = {r["response_source"]: int(r["rows"]) for r in csv.DictReader(stream)}
    x, y, a, b = (
        load(folder, k) for k in ("resp_start", "resp_len", "inst_start", "inst_len")
    )
    tokens = load(BASE, "tokens.base")
    tok = Tokenizer.from_file(str(TOKENIZER))
    rng = np.random.default_rng(12016)
    for name, stage in [
        ("ultra", "sampled_dfm16_release_v1_20261205"),
        ("silo", "sampled_dfm16_silo_finnish_v1_20261208"),
    ]:
        groups = defaultdict(list)
        for repo, (lo, hi) in bounds(stage, coords):
            ids = np.flatnonzero((x >= lo) & (x < hi))
            print(repo, len(ids), counts[repo], flush=True)
            if len(ids) != counts[repo]:
                raise ValueError("source allocation")
            for i in rng.choice(ids, 4000, replace=False):
                prompt = tok.decode(
                    tokens[int(a[i]) : int(a[i]) + int(b[i])].tolist(),
                    skip_special_tokens=False,
                )
                response = tok.decode(
                    tokens[int(x[i]) : int(x[i]) + int(y[i])].tolist(),
                    skip_special_tokens=False,
                )
                task = next(
                    (
                        k
                        for k, pattern in CUES.items()
                        if re.search(pattern, prompt, re.IGNORECASE)
                    ),
                    "other",
                )
                thinking = "<|channel>" in response or "thinking-r1" in repo
                length = int(np.searchsorted([512, 1536], int(b[i]) + int(y[i])))
                groups[thinking, task, length].append(
                    {
                        "id": f"v11/0/{i}",
                        "repo": repo,
                        "task_proxy": task,
                        "thinking": thinking,
                        "length_bin": length,
                        "prompt": prompt,
                        "response": response,
                    }
                )
        selected = []
        while len(selected) < 2000:
            active = [g for g in groups.values() if g]
            if not active:
                raise ValueError("short sample")
            for group in active:
                selected.append(group.pop())
                if len(selected) == 2000:
                    break
        immutable_rows(OUT / (name + ".jsonl"), selected)


if __name__ == "__main__":
    main()
