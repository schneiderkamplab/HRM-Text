"""Count all allocations and exercise the real loader before release."""

import hashlib
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_qualify import loader, pack

from .build import OUT, load, read, write


def packing(e):
    folder = OUT / f"epoch_{e}"
    return pack.count(load(folder / "inst_len.npy") + load(folder / "resp_len.npy") - 1)


def main():
    loader.Q = OUT
    meta = read(OUT / "metadata.json")
    reports = []
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        staging = Path(tmp)
        for p in OUT.iterdir():
            if p.name != "metadata.json":
                (staging / p.name).symlink_to(p.resolve())
        meta.update(
            training_ready=True,
            total_length=round(
                sum(read(OUT / f"epoch_{i}/review.json")["tokens"] for i in range(3))
                / 3
            ),
        )
        write(staging / "metadata.json", meta)
        with ProcessPoolExecutor(3) as pool:
            jobs = [pool.submit(packing, e) for e in range(3)]
            for e, job in enumerate(jobs):
                info, updates = job.result()
                r = read(OUT / f"epoch_{e}/review.json")
                assert (
                    info["rows"] == r["rows"]
                    and info["autoregressive_tokens"] == r["tokens"] - r["rows"]
                )
                np.save(OUT / f"updates-{e}.npy", updates)
                info["loader"] = loader.smoke(staging, e, info)
                reports.append(info)
                print(info, flush=True)
    write(OUT / "validated.json", reports)
    meta.update(
        qualification_sha256=hashlib.sha256(
            (OUT / "validated.json").read_bytes()
        ).hexdigest(),
        qualification_required=False,
    )
    write(OUT / "metadata.json", meta)


if __name__ == "__main__":
    main()
