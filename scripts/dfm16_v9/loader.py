"""Isolated production-loader check for a patch without publishing a training sample."""

import json
import tempfile
from pathlib import Path

import numpy as np

from scripts.dfm16_qualify import loader
from scripts.dfm16_v7.finish import sha, write
from scripts.dfm16_v8.recover import OUT as PARENT
from scripts.dfm16_v9.prepare import Q, load


def main():
    out = Q / f"patch-{sum(1 for _ in (Q / 'semantic.jsonl').open())}"
    tokens = load(out, "tokens.suffix")
    rows = load(out, "rows")
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        root = Path(tmp)
        epoch = root / "epoch_0"
        epoch.mkdir()
        (root / "tokens.npy").symlink_to((out / "tokens.suffix.npy").resolve())
        meta = json.loads((PARENT / "metadata.json").read_text())
        meta.update(training_ready=True, total_length=len(tokens))
        write(root / "metadata.json", meta)
        a, n, y = rows[:, 5:].T
        arrays = [a, n, a + n, y]
        for field, v in zip(loader.FIELDS, arrays, strict=True):
            np.save(epoch / (field + ".npy"), v.astype("u8"))
        ds = loader.V1Dataset(
            loader.V1DatasetConfig(
                seed=161205,
                dataset_path=str(root),
                batch_max_length=loader.CAP,
                drop_last_batch=False,
                target_only=True,
                preserve_epoch_tail=True,
                rank=0,
                num_replicas=1,
            )
        )
        ds._load_dataset_before_epoch_begin()
        seen = []
        for batch, info in ds._sampler.iter_with_info(0):
            loader.check(ds, batch, arrays, tokens, np.array([]))
            seen.extend(batch)
        if sorted(seen) != list(range(len(rows))):
            raise ValueError("coverage")
    write(
        out / "loader.json",
        {
            "checked": len(seen),
            "tokens_sha256": sha(out / "tokens.suffix.npy"),
            "indices_sha256": sha(out / "rows.npy"),
        },
    )


if __name__ == "__main__":
    from scripts.dfm16_v9.judge import writable

    writable()
    main()
