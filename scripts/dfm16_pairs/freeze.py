"""Record the exact decision inputs and outputs used for this review build."""

import hashlib
from pathlib import Path

from scripts.dfm16_pairs.build import DEST, ROOT


def files():
    yield from sorted(Path("scripts/dfm16_pairs").glob("*.py"))
    for pattern in (
        "*.json",
        "*.jsonl",
        "*.csv",
        "*.npy",
        "synthetic/*.json",
        "synthetic/*.jsonl",
    ):
        yield from sorted(ROOT.glob(pattern))
    yield DEST / "metadata.json"
    for e in range(3):
        for name in ["inventory.csv", "excluded_parent_rows.npy", "review.json"]:
            yield DEST / f"epoch_{e}" / name


if __name__ == "__main__":
    if not (ROOT / "verified.json").is_file():
        raise RuntimeError("Run verify first")
    lines = []
    for path in files():
        with path.open("rb") as f:
            lines.append(
                hashlib.file_digest(f, "sha256").hexdigest() + "  " + str(path) + "\n"
            )
    (ROOT / "SHA256SUMS").write_text("".join(lines))
