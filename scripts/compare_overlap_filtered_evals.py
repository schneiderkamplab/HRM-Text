#!/usr/bin/env python3
"""Print the DFM15 overlap-filtered full-evaluation comparison as Markdown.

Run from the DFM checkout: python scripts/compare_overlap_filtered_evals.py
The Mimir checkout can be read locally (--mimir-root) or over SSH.
"""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1] if __file__ != "<stdin>" else Path.cwd()
sys.path.insert(0, str(ROOT / "scripts"))
import log_dfm5_headline_averages as scoring

AUDIT = ROOT / "wiki/pages/dfm15-plan/contaminated-evaluation-datasets-2026-12-06.md"
# The historical semantic-v1 comparison has no legacy model_graded_fact
# score for this task. Its v2 metric belongs to a different aggregate.
LEGACY_IDIOM = "dfm_eval/generative-talemaader/model_graded_fact/accuracy"
LABELS = {"overall": "Overall", "danish": "Danish", "english": "English",
          "math_code": "Math/Code", "standard": "Standard", "dfm": "DFM", "euroeval": "EuroEval"}


def exclusions(path, keys):
    prefixes = {"dfm": "dfm_eval", "standard": "eval", "euroeval": "euroeval"}
    removed = set()
    for line in path.read_text().splitlines():
        columns = [cell.strip() for cell in line.split("|")]
        if len(columns) < 4 or columns[1] not in prefixes:
            continue
        suite, task = columns[1], columns[2].strip("`")
        position = 3 if suite == "euroeval" else 1
        matches = [k for k in keys if k.startswith(prefixes[suite] + "/") and k.split("/")[position] == task]
        if len(matches) != 1:
            raise ValueError(f"Unmatched or ambiguous audit entry: {suite}/{task}")
        removed.update(matches)
    if not removed:
        raise ValueError(f"No audited datasets in {path}")
    return removed


def read_publication(path, step):
    data = json.loads(path.read_text())
    if data["step"] != step or data["ckpt_tag"] != f"step_{step}":
        raise ValueError(f"Wrong checkpoint in {path}")
    return data["row"]


def mimir_inputs(root):
    result = {}
    base = root / "logs/training/prelude-mimir2-return-20261204/evals"
    for step in (150000, 200000):
        result[f"Prelude-SFT {step // 1000}K"] = read_publication(
            base / f"step_{step}/publication/checkpoint_metrics.json", step)
    base_paths = [root / "logs" / family / "dfm15_XL" / "step_3800000"
                  for family in ("eval", "dfm_evals", "euroeval")]
    result["v18_head"] = scoring.gather_metrics(scoring.EvalItem(3800000, 0, *base_paths))
    full = result["v18_head"].copy()
    for family, campaign in [("dfm_evals", "dfm13_multilingual"), ("dfm_evals", "dfm14_extension"),
                             ("dfm_evals", "andersen_xl_backfill"), ("euroeval", "dfm13_multilingual")]:
        directory = root / "logs" / family / campaign / "step_3800000"
        pattern = "step_3800000/*/merged_metrics.json" if family == "euroeval" else "*/merged_metrics.json"
        for path in directory.glob(pattern):
            full.update(scoring.load_metrics(path))
    wave = root / "logs/scheduler/dfm12_XL_epoch11_noidentity/wave34/step_3800000"
    for pattern in ("dfm/*/merged_metrics.json", "euroeval/step_3800000/*/merged_metrics.json"):
        for path in wave.glob(pattern):
            full.update(scoring.load_metrics(path))
    result["v18_full"] = full
    return result


def aggregate(row, groups, removed):
    scores = {}
    for group, raw_keys in groups.items():
        keys = [scoring.SEMANTIC_DALA_KEY if k == scoring.STRICT_DALA_KEY else k
                for k in raw_keys if k not in removed and k != LEGACY_IDIOM]
        value, count = scoring.section_average(row, keys)
        if not keys or count != len(keys):
            raise ValueError(f"Incomplete {group}: {count}/{len(keys)} valid metrics")
        scores[group] = value
    return scores


def full_eval_keys(manifest, removed):
    """Select one primary score from each benchmark's merged artifact."""
    preferred = set().union(*scoring.SUITE_KEYS.values())
    for path in (ROOT / "config").glob("multilingual_headline_populations*.json"):
        for population in json.loads(path.read_text())["populations"]:
            for tasks in population["metrics"].values():
                preferred.update(metric["key"] for metric in tasks.values())
    preferred.discard(scoring.STRICT_DALA_KEY)
    preferred.update({scoring.SEMANTIC_DALA_KEY,
                      "dfm_eval/andersen_modernization/chrf3pp/mean",
                      "dfm_eval/generative-talemaader/model_graded_fact_v2/accuracy"})
    euro_primary = {"sentiment-classification": "macro_f1", "reading-comprehension": "f1",
                    "knowledge": "accuracy", "common-sense-reasoning": "accuracy",
                    "linguistic-acceptability": "macro_f1", "instruction-following": "instruction_accuracy",
                    "summarization": "chr_f3pp"}
    keys = set()
    for entry in json.loads(manifest.read_text())["inputs"]:
        if entry["kind"] != "merge":
            continue
        metrics = scoring.load_metrics(Path(entry["path"]))
        matches = preferred.intersection(metrics)
        if any("/semantic_v1/macro_f1" in k for k in matches):
            matches = {k for k in matches if "/semantic_v1/macro_f1" in k}
        if not matches:
            matches = {k for k in metrics if k.startswith("euroeval/") and
                       len(k.split("/")) == 5 and euro_primary.get(k.split("/")[2]) == k.split("/")[-1]}
        if len(matches) != 1 or keys.intersection(matches):
            raise ValueError(f"Ambiguous or missing benchmark score in {entry['path']}: {matches}")
        keys.update(matches)
    if not removed <= keys:
        raise ValueError(f"Unmatched exclusions: {removed - keys}")
    return sorted(keys - removed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-small-4", action="store_true", help="Include the completed Mistral Small 4 evaluation")
    parser.add_argument("--include-ministral", action="store_true")
    parser.add_argument("--include-apertus", action="store_true")
    parser.add_argument("--audit", type=Path, default=AUDIT)
    parser.add_argument("--mimir-root", type=Path, help="Local path to the Mimir checkout")
    parser.add_argument("--ssh-host", default="ucloud@ssh.cloud.sdu.dk")
    parser.add_argument("--ssh-port", type=int, default=2166)
    parser.add_argument("--remote-root", default="/work/mimir/HRM-Text")
    args = parser.parse_args()
    if args.mimir_root:
        inputs = mimir_inputs(args.mimir_root)
    else:
        cmd = f"cd {shlex.quote(args.remote_root)} && python - --emit-inputs"
        raw = subprocess.check_output(["ssh", "-o", "BatchMode=yes", "-p", str(args.ssh_port),
                                       args.ssh_host, cmd], input=Path(__file__).read_bytes())
        inputs = json.loads(raw)
    for label, slug in [("Qwen 3.5 9B", "qwen3.5-9b"), ("Gemma 4 E4B-IT", "gemma-4-e4b-it")]:
        plan = ROOT / "logs/scheduler" / f"external-{slug}-no-thinking-dfm-full"
        inputs[label] = read_publication(plan / "checkpoint_metrics.json", 0)
    if args.include_small_4:
        plan = ROOT / "logs/scheduler/external-mistral-small-4-119b-2603-dfm-full"
        inputs["Mistral Small 4"] = read_publication(plan / "checkpoint_metrics.json", 0)
    if args.include_ministral:
        directory = ROOT / "logs/scheduler/external-ministral-3-14b-instruct-2512-bf16-dfm-full"
        inputs["Ministral 3 14B"] = read_publication(directory / "checkpoint_metrics.json", 0)
    if args.include_apertus:
        for size in ("8b", "70b"):
            directory = ROOT / "logs/scheduler" / f"external-apertus-v1.5-{size}-dfm-full"
            inputs[f"Apertus v1.5 {size.upper()}"] = read_publication(directory / "checkpoint_metrics.json", 0)
    head, full = inputs.pop("v18_head"), inputs.pop("v18_full")
    models = {k: (v, v) for k, v in inputs.items()}
    models["Mimir v1.8"] = (head, head)
    catalog = full_eval_keys(plan / "publication.json", set())
    removed = exclusions(args.audit, catalog)
    full_keys = sorted(set(catalog) - removed)
    results = {}
    for model, (headline, suite) in models.items():
        sections = aggregate(headline, {k: v for k, v in scoring.SECTION_KEYS.items() if k in LABELS}, removed)
        overall, coverage = scoring.section_average(full if model == "Mimir v1.8" else suite, full_keys)
        if coverage != len(full_keys):
            print(f"{model}: {coverage}/{len(full_keys)} benchmark scores, Overall unavailable", file=sys.stderr)
            overall = None
        results[model] = {**sections, "overall": overall,
                          **aggregate(suite, scoring.SUITE_KEYS, removed)}
    order = sorted(results, key=lambda m: results[m]["overall"] if results[m]["overall"] is not None else -1, reverse=True)
    print("| Filtered eval (%) | " + " | ".join(order) + " |")
    print("|---|" + "---:|" * len(order))
    for key, label in LABELS.items():
        values = [round(results[m][key] * 100, 2) if results[m][key] is not None else None for m in order]
        best = max(v for v in values if v is not None)
        print(f"| {label} | " + " | ".join(f"**{v:.2f}**" if v == best else f"{v:.2f}" if v is not None else "—" for v in values) + " |")


if __name__ == "__main__":
    if sys.argv[1:] == ["--emit-inputs"]:
        print(json.dumps(mimir_inputs(ROOT)))
    else:
        main()
