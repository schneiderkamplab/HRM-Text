"""Measure steady-state compact scanner throughput using the production entry point."""

import argparse
import math
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

from .manifest import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument(
        "--reserve-processes",
        type=int,
        default=0,
        help="include other running audit processes in the 256-process limit",
    )
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--tokens", type=int, default=2**30)
    parser.add_argument("--partition-size", type=int, default=2**20)
    parser.add_argument(
        "--resume",
        type=Path,
        help="reuse completed worker-count trials in this calibration directory",
    )
    args = parser.parse_args()
    short = json.loads((args.audit / "calibration.json").read_text())
    root = args.resume or args.audit / "sustained-calibration" / str(time.time_ns())
    limit = min(254 - args.reserve_processes, len(os.sched_getaffinity(0)))
    if limit < 1 or args.tokens // args.partition_size < 8:
        parser.error("insufficient workers or partitions")
    measurements = []
    first = None
    first_dir = None
    for workers in sorted({min(limit, n) for n in (16, 32, 64, 128, 254)}):
        directory = root / str(workers)
        directory.mkdir(parents=True, exist_ok=True)
        for name in (
            "items.jsonl",
            "pins.json",
            "coverage.json",
            "editions.json",
            "corpus.json",
        ):
            if not (directory / name).exists():
                os.link(args.audit / name, directory / name)
        parts = directory / "partitions" / short["identity"]
        timing = directory / "timing.json"
        if len(list(parts.glob("*.json"))) != math.ceil(
            args.tokens / args.partition_size
        ):
            t = time.monotonic()
            before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_inblock
            with (directory / "scanner.log").open("w") as stream:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "scripts.dfm15_audit.scan",
                        str(directory),
                        "--workers",
                        str(workers),
                        "--near",
                        "--choice-sets",
                        "--bounded-short",
                        "--compact",
                        "--start",
                        str(args.start),
                        "--tokens",
                        str(args.tokens),
                        "--partition-size",
                        str(args.partition_size),
                    ],
                    check=True,
                    stdout=stream,
                    env={
                        **os.environ,
                        "OPENBLAS_NUM_THREADS": "1",
                        "OMP_NUM_THREADS": "1",
                        "MKL_NUM_THREADS": "1",
                        "TOKENIZERS_PARALLELISM": "false",
                    },
                )
            timing.write_text(
                json.dumps(
                    {
                        "seconds": time.monotonic() - t,
                        "os_input_blocks": resource.getrusage(
                            resource.RUSAGE_CHILDREN
                        ).ru_inblock
                        - before,
                    }
                )
            )
        timing_data = json.loads(timing.read_text()) if timing.exists() else {}
        entries = []
        checksums = {}
        for path in (directory / "partitions" / short["identity"]).glob("*.json"):
            r = json.loads(path.read_text())
            entries.append((path.stat().st_mtime_ns, r))
            checksums[r["start"]] = r["sha256"]
            if digest(path.with_suffix(".jsonl")) != r["sha256"]:
                raise ValueError(f"invalid trial receipt {path}")
        expected = set(range(args.start, args.start + args.tokens, args.partition_size))
        if (
            set(checksums) != expected
            or sum(r["end"] - r["start"] for _, r in entries) != args.tokens
        ):
            raise ValueError(f"coverage disagreement at pool size {workers}")
        differences = 0
        if first is None:
            first, first_dir = checksums, parts
        else:
            for _, r in entries:
                if r["sha256"] == first[r["start"]]:
                    continue
                filename = f"{r['start']}-{r['end']}.jsonl"
                if sorted((parts / filename).read_bytes().splitlines()) != sorted(
                    (first_dir / filename).read_bytes().splitlines()
                ):
                    raise ValueError(
                        f"match content differs in {filename} at pool size {workers}"
                    )
                differences += 1
        entries.sort(key=lambda entry: entry[0])
        # Middle 80% of completions measures a busy pool without index/fork startup or drain.
        left, right = len(entries) // 10, len(entries) * 9 // 10
        seconds = (entries[right][0] - entries[left][0]) / 1e9
        tokens = sum(r["end"] - r["start"] for _, r in entries[left + 1 : right + 1])
        rate = tokens / seconds
        measurement = {
            "workers": workers,
            "seconds": timing_data.get("seconds"),
            "order_only_partitions": differences,
            "steady_seconds": seconds,
            "steady_tokens": tokens,
            "tokens_per_second": rate,
            "logical_bytes_per_second": 4 * rate,
            "os_input_blocks": timing_data.get("os_input_blocks"),
            "peak_worker_rss_kib": max(r["peak_worker_rss_kib"] for _, r in entries),
            "candidate_rows": sum(r["hits"] for _, r in entries),
        }
        measurements.append(measurement)
        print(json.dumps(measurement), flush=True)
    best = max(r["tokens_per_second"] for r in measurements)
    chosen = next(r for r in measurements if r["tokens_per_second"] >= 0.95 * best)
    result = {
        "identity": short["identity"],
        "start": args.start,
        "tokens": args.tokens,
        "measurements": measurements,
        "workers": chosen["workers"],
        "estimated_seconds": json.loads((args.audit / "corpus.json").read_text())[
            "shape"
        ][0]
        / chosen["tokens_per_second"],
        "reserved_processes": args.reserve_processes,
    }
    (args.audit / "calibration-sustained.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
