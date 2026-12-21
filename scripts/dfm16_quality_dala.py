"""Count actual yes/no supervision rather than inferring balance from source names."""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_quality_exposure import DATA, OUT, RANGES, array


def census():
    parent = Path(json.loads((DATA / "sampled_dfm16/ready.json").read_text())["base"])
    ranges = json.loads(RANGES.read_text())["ranges"]
    limits = np.array([r["end"] for r in ranges])
    labels = [r["source"].split("__")[0] for r in ranges]
    wanted = np.array(
        [
            s.startswith(("dfm12-dala-", "dfm13_dala_v2_compact_"))
            and s.endswith("acceptability")
            for s in labels
        ]
    )
    offsets = array(parent, "resp_start")
    lengths = array(parent, "resp_len")
    tokens = np.load(parent / "tokens.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((DATA / "sampled_dfm16/metadata.json").read_text())[
            "tokenizer_info"
        ]["tokenizer_path"]
    )
    for label, idx in (("yes", 4443), ("no", 1904)):
        if (
            tok.decode([idx, 106, 107], skip_special_tokens=False).strip()
            != label + "<turn|>"
        ):
            raise ValueError("Unexpected tokenizer")
    parts = []
    for i in range(0, len(offsets), 2000000):
        sl = slice(i, i + 2000000)
        ids = limits.searchsorted(offsets[sl], side="right")
        keep = wanted[ids]
        if np.any(lengths[sl][keep] != 3):
            raise ValueError("Unexpected answer length")
        parts.append(offsets[sl][keep])
    positions = np.sort(np.concatenate(parts))
    totals = Counter()
    for i in range(0, len(positions), 1000000):
        x = positions[i : i + 1000000]
        ids = limits.searchsorted(x, side="right")
        target = tokens[x]
        if not (
            np.all(tokens[x + 1] == 106)
            and np.all(tokens[x + 2] == 107)
            and np.all((target == 1904) | (target == 4443))
        ):
            raise ValueError("Unexpected answer encoding")
        for code, count in zip(
            *np.unique(ids * 2 + (target == 4443), return_counts=True), strict=True
        ):
            totals[labels[code // 2], code % 2] += int(count)
        print(i + len(x), flush=True)
    expected = Counter()
    with (OUT / "review-inventory-0.csv").open() as f:
        for r in csv.DictReader(f):
            expected[r["response_source"].split("__")[0]] += int(r["rows"])
    with (OUT / "dala-labels.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "no", "yes", "no_share"])
        for name in sorted({s for s, k in totals}):
            no, yes = totals[name, 0], totals[name, 1]
            if no + yes != expected[name]:
                raise ValueError(name)
            writer.writerow([name, no, yes, no / (no + yes)])


if __name__ == "__main__":
    census()
