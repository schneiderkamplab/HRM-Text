#!/usr/bin/env python3
"""Merge sharded standard evaluation logs and optionally log to W&B."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any


def epoch_label(epoch: float) -> str:
    return str(int(epoch)) if epoch.is_integer() else str(epoch).replace(".", "p")


def parse_metrics(path: Path, benchmark: str) -> dict[str, float]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    match = re.search(rf"--- {re.escape(benchmark)} ---\n(?P<body>.*?)(?:\n--- |\Z)", text, re.S)
    if match is None:
        raise ValueError(f"Missing {benchmark} summary in {path}")

    metrics: dict[str, float] = {}
    for line in match.group("body").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.replace(".", "").strip()
        value = value.strip()
        if not key:
            continue
        try:
            parsed = float(value)
        except ValueError:
            continue
        if math.isfinite(parsed):
            metrics[key] = parsed

    if "n" not in metrics:
        raise ValueError(f"Missing {benchmark} n metric in {path}")
    return metrics


def compute_merged(paths: list[Path], benchmark: str) -> dict[str, float]:
    parsed = [parse_metrics(path, benchmark) for path in paths]
    if benchmark == "MMLU":
        return compute_merged_mmlu(parsed)

    total_n = int(sum(int(metrics["n"]) for metrics in parsed))
    if total_n <= 0:
        raise ValueError(f"No {benchmark} samples found.")

    keys = sorted(set().union(*(metrics.keys() for metrics in parsed)) - {"n"})
    merged = {"n": float(total_n)}
    for key in keys:
        numer = 0.0
        denom = 0
        for metrics in parsed:
            if key not in metrics:
                continue
            n = int(metrics["n"])
            numer += metrics[key] * n
            denom += n
        if denom:
            merged[key] = numer / denom
    return merged


def compute_merged_mmlu(parsed: list[dict[str, float]]) -> dict[str, float]:
    """Merge MMLU by subject rather than treating its macro ``n`` as samples."""
    subjects = sorted(
        key.removeprefix("n_")
        for metrics in parsed
        for key in metrics
        if key.startswith("n_")
    )
    subjects = sorted(set(subjects))
    if not subjects:
        raise ValueError("No MMLU subject metrics found.")

    merged: dict[str, float] = {"n": float(len(subjects))}
    for subject in subjects:
        n_key = f"n_{subject}"
        total_n = int(sum(int(metrics.get(n_key, 0)) for metrics in parsed))
        if total_n <= 0:
            raise ValueError(f"No MMLU samples found for subject {subject!r}.")
        merged[n_key] = float(total_n)
        for prefix in ("acc", "invalid"):
            key = f"{prefix}_{subject}"
            numerator = sum(
                metrics[key] * int(metrics.get(n_key, 0))
                for metrics in parsed
                if key in metrics
            )
            merged[key] = numerator / total_n

    for prefix in ("acc", "invalid"):
        merged[prefix] = sum(merged[f"{prefix}_{subject}"] for subject in subjects) / len(subjects)
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path, help="Shard evaluation log files.")
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--epoch", type=float, required=True)
    parser.add_argument("--step", type=int, default=None)
    parser.add_argument("--project")
    parser.add_argument("--run-id")
    parser.add_argument("--run-name")
    parser.add_argument("--prefix", default="eval")
    parser.add_argument("--log-wandb", action="store_true")
    args = parser.parse_args()

    metrics = compute_merged(args.logs, args.benchmark)
    metric_prefix = f"{args.prefix}/{args.benchmark}"
    logged_metrics = {f"{metric_prefix}/{key}": value for key, value in metrics.items()}
    payload: dict[str, Any] = {
        "epoch": args.epoch,
        "step": args.step,
        "num_samples": int(metrics["n"]),
        "metrics": logged_metrics,
        "inputs": [str(path) for path in args.logs],
    }

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))

    if args.log_wandb:
        try:
            from wandb_writer_lock import wandb_writer_lock
        except ModuleNotFoundError:
            from scripts.wandb_writer_lock import wandb_writer_lock

        with wandb_writer_lock(args.run_id):
            if not (args.project and args.run_id and args.run_name):
                raise ValueError("--project, --run-id, and --run-name are required with --log-wandb.")
            import wandb

            run = wandb.init(project=args.project, id=args.run_id, name=args.run_name, resume="allow")
            assert run is not None
            epoch_key = f"{args.prefix}/epoch"
            wandb.define_metric(epoch_key)
            wandb.define_metric(f"{args.prefix}/*", step_metric=epoch_key)
            row = {epoch_key: args.epoch, **logged_metrics}
            train_step_key = f"{args.prefix}/train_step"
            if args.step is not None:
                wandb.define_metric(train_step_key)
                row[train_step_key] = args.step
            from log_dfm5_headline_averages import define_present_headline_metrics

            define_present_headline_metrics(wandb, row, epoch_key=epoch_key)
            wandb.log(row, commit=True)
            summary = {epoch_key: args.epoch, f"{args.prefix}/last_epoch": args.epoch}
            if args.step is not None:
                summary[train_step_key] = args.step
                summary[f"{args.prefix}/last_train_step"] = args.step
            label = epoch_label(args.epoch)
            for key, value in logged_metrics.items():
                summary[key] = value
                summary[f"{key}/epoch_{label}"] = value
            run.summary.update(summary)
            wandb.finish()


if __name__ == "__main__":
    main()
