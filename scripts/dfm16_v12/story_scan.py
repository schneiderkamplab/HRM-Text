"""Screen raw story texts before translation. Repeat on rendered additions at release."""

import tempfile
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import file_hash, load, rows
from scripts.dfm16_qualify.scan import TOKENIZER
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6 import admit
from scripts.dfm16_v12.story_sources import ROOT


def scan():
    tok = Tokenizer.from_file(str(TOKENIZER))
    intake = load(ROOT / "intake.json")
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        admit.OUT = Path(tmp)
        for lang in ("en", "da"):
            path = ROOT / f"{lang}-reserve.jsonl"
            pin = intake["outputs"][path.name]["sha256"]
            if file_hash(path) != pin:
                raise ValueError("reserve changed")
            records = list(rows(path))
            lengths = []
            with (Path(tmp) / "raw").open("wb") as stream:
                for i in range(0, len(records), 512):
                    batch = tok.encode_batch(
                        [r["text"] for r in records[i : i + 512]],
                        add_special_tokens=False,
                    )
                    for encoding in batch:
                        lengths.append(len(encoding.ids))
                        stream.write(np.asarray(encoding.ids, dtype="<i4").tobytes())
            np.save(
                Path(tmp) / "tokens.suffix.npy",
                np.memmap(Path(tmp) / "raw", dtype="<i4", mode="r"),
            )
            ends = np.cumsum(lengths)
            hits = set()
            for left, right in admit.scan():
                hits.update(
                    range(
                        int(ends.searchsorted(left, side="right")),
                        int(ends.searchsorted(right)) + 1,
                    )
                )
            immutable(
                ROOT / f"{lang}-scan.json",
                {
                    "reserve_sha256": pin,
                    "rows": len(records),
                    "tokens": int(ends[-1]),
                    "excluded": [records[i]["family"] for i in sorted(hits)],
                    "queries": file_hash(admit.Q / "queries.bin"),
                    "training_ready": False,
                },
            )


if __name__ == "__main__":
    scan()
