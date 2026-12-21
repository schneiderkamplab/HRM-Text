"""Freeze benchmark fields from a DFM15 scheduler snapshot and its completed runs."""

import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from pyarrow import ipc

PLAN = Path("logs/scheduler/B_dfm15_gemma4_epoch1_20261103")
CORPUS = Path("incoming/mimir-xl-20261015/data/sampled_dfm15")
TOKENIZER = Path("../brainsurgery/models/gemma4_31b/tokenizer.json")
RANGES = Path(
    "data/category_preparation/dfm15-epoch0-source-domains-20261020/category-manifest.json"
)
PILOT = {
    "MMLU",
    "multi_wiki_qa",
    "multi-wiki-qa-da",
    "dala",
    "gec_dala",
    "dala_v2_da",
    "gec_dala_v2_da",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def mmlu(directory):
    (path,) = directory.glob("generations/*/MMLU.generations.jsonl")
    (log,) = directory.glob("MMLU_shard*.log")
    counts = dict(re.findall(r"^n_(\w+)\.*: (\d+)$", log.read_text(), re.MULTILINE))
    actual = Counter()
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            subject = row["ground_truth"]["subject"]
            actual[subject] += 1
            prompt = row["prompt"].split("\n\n", 1)[1]
            blocks = re.split(r"\nAnswer: ([ABCD])\n\n", prompt)
            for i in range(0, len(blocks), 2):
                scored = i == len(blocks) - 1
                block = blocks[i].removesuffix("\nAnswer:")
                parts = re.split(r"\n[ABCD]\. ", block, maxsplit=4)
                if len(parts) != 5:
                    raise ValueError(
                        f"unrecognized MMLU choices at {path}:{row['index']}"
                    )
                stem, *choices = parts
                gold = row["ground_truth"]["gold"] if scored else blocks[i + 1]
                identity = (
                    f"{path.parent.name}:{row['index']}"
                    if scored
                    else hashlib.sha256(block.encode()).hexdigest()
                )
                yield {
                    "id": f"{subject}/{identity}",
                    "split": "test" if scored else "dev",
                    "use": "scored" if scored else "demonstration",
                    "fields": {"question": stem},
                    "choices": choices,
                    "answers": [choices[ord(gold) - 65]],
                    "subject": subject,
                }
    if actual != {key: int(n) for key, n in counts.items()}:
        raise ValueError(f"subject denominators differ at {path}")


def inspect_items(directory, name):
    (path,) = directory.glob("inspect/*.eval")
    with zipfile.ZipFile(path) as archive:
        header = json.loads(archive.read("header.json"))
        dataset = header["eval"]["dataset"]
        observed = []
        for member in archive.namelist():
            if not member.startswith("samples/") or not member.endswith(".json"):
                continue
            row = json.loads(archive.read(member))
            prompt, meta = row["input"], row["metadata"]
            observed.append(str(row["id"]))
            if name == "multi_wiki_qa":
                passage, question = prompt.removeprefix("Tekst: ").rsplit(
                    "\n\nBesvar følgende spørgsmål", 1
                )
                fields = {
                    "context": passage,
                    "question": question.split("Spørgsmål: ", 1)[1],
                }
            elif name == "dala":
                fields = {"sentence": meta["text"]}
            elif name == "gec_dala":
                fields = {
                    "sentence": prompt.rsplit("\nSætning: ", 1)[1].removesuffix(
                        "\nSvar:"
                    )
                }
            else:
                fields = {"sentence": prompt.split("\n\n", 1)[1]}
            target = row["target"]
            yield {
                "id": str(row["id"]),
                "use": "scored",
                "split": meta.get("split", header["eval"]["task_args"].get("split")),
                "fields": fields,
                "answers": target if isinstance(target, list) else [target],
                "pair_id": meta.get("pair_id"),
                "dataset": dataset.get("location"),
            }
        if (
            header["status"] != "success"
            or len(observed) != header["results"]["completed_samples"]
            or Counter(observed) != Counter(map(str, dataset["sample_ids"]))
        ):
            raise ValueError(f"incomplete Inspect samples at {path}")


def euro(directory):
    (path,) = directory.glob(
        "cache/EuroEval___multi-wiki-qa-da-mini/default/*/*/*-val.arrow"
    )
    receipt = json.loads((directory / "euroeval_benchmark_results.jsonl").read_text())
    details = receipt["eval_library"]["additional_details"]
    if details["few_shot"] != "false" or details["validation_split"] != "true":
        raise ValueError("unexpected EuroEval split or prompt configuration")
    with (directory / "proxy_payloads.jsonl").open() as stream:
        prompts = [
            json.loads(line)["outgoing"]["messages"][-1]["content"] for line in stream
        ]
    prompts = [" ".join(p.split()) for p in prompts]
    rows = ipc.open_stream(str(path)).read_all().to_pylist()
    matched = 0
    for position, row in enumerate(rows):
        if any(
            " ".join(row["question"].split()) in p
            and " ".join(row["context"].split()) in p
            for p in prompts
        ):
            matched += 1
            yield {
                "id": f"{position}/{row['id']}",
                "fields": {k: row[k] for k in ("question", "context")},
                "split": "val",
                "use": "scored",
                "answers": row["answers"]["text"],
                "revision": path.parent.name,
                "dataset": "EuroEval/multi-wiki-qa-da-mini",
            }
    if matched != len(rows):
        raise ValueError(f"reconciled {matched}/{len(rows)} validation rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--step", type=int, default=550000)
    parser.add_argument("--full-registry", action="store_true")
    parser.add_argument("--retry-gaps", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    snapshot = args.plan / "plan.snapshot.tsv"
    coverage, items, pins = {}, {}, {}
    if args.retry_gaps:
        if not args.full_registry:
            parser.error("--retry-gaps requires --full-registry")
        coverage = json.loads((args.out / "coverage.json").read_text())
        pins = json.loads((args.out / "pins.json").read_text())
        retry = {
            gap.split(": ", 1)[0]
            for entry in coverage.values()
            for gap in entry["gaps"]
        }
        for entry in coverage.values():
            entry["gaps"] = []
        with (args.out / "items.jsonl").open() as stream:
            for row in map(json.loads, stream):
                items[row["suite"], row["task"], row["use"], row["id"]] = row
    for path in [
        snapshot,
        TOKENIZER,
        RANGES,
        *CORPUS.glob("*.json"),
        CORPUS / "chat_template.jinja",
    ]:
        pins[str(path)] = digest(path)
    with snapshot.open() as stream:
        for job in csv.DictReader(stream, delimiter="\t"):
            if not job["job_id"].startswith(f"b-dfm15-{args.step}-") or not job[
                "action"
            ].startswith("eval_"):
                continue
            if args.retry_gaps and job["job_id"] not in retry:
                continue
            name, suite = job["name"], job["family"]
            entry = coverage.setdefault(
                f"{suite}/{name}", {"jobs": 0, "loaded": 0, "gaps": []}
            )
            if not args.retry_gaps:
                entry["jobs"] += 1
            if name not in PILOT and not args.full_registry:
                entry["gaps"] = ["field adapter pending"]
                continue
            directory = args.plan / "rows" / job["job_id"]
            try:
                adapter = (
                    mmlu(directory)
                    if name == "MMLU"
                    else (
                        euro(directory)
                        if name == "multi-wiki-qa-da"
                        else inspect_items(directory, name)
                    )
                )
                if name not in PILOT:
                    from scripts.dfm15_audit import registry

                    if suite == "euroeval":
                        adapter = registry.euro_rows(directory, name)
                    elif suite == "standard":
                        adapter = registry.standard(directory, name)
                    else:
                        adapter = registry.inspect_rows(directory, name)
                rows = list(adapter)
                for path in [
                    *directory.glob("inspect/*.eval"),
                    *directory.glob("generations/*/*.jsonl"),
                    *directory.glob("proxy_payloads.jsonl"),
                    *directory.glob("euroeval_benchmark_results.jsonl"),
                    *directory.glob("scored_predictions.jsonl"),
                    *directory.glob("cache/*/default/*/*/*-val.arrow"),
                    *directory.glob("cache/*/default/*/*/*-test.arrow"),
                ]:
                    pins[str(path)] = digest(path)
                for row in rows:
                    if row.get("unresolved"):
                        entry["gaps"].append(f"{job['job_id']}: {row['unresolved']}")
                        continue
                    key = (suite, name, row["use"], row["id"])
                    if key not in items:
                        items[key] = dict(
                            row,
                            task=name,
                            suite=suite,
                            language=row.get(
                                "language", "en" if name == "MMLU" else "da"
                            ),
                            jobs=[],
                        )
                        entry["loaded"] += 1
                    if job["job_id"] not in items[key]["jobs"]:
                        items[key]["jobs"].append(job["job_id"])
            except (
                ValueError,
                KeyError,
                OSError,
                IndexError,
                TypeError,
                zipfile.BadZipFile,
            ) as error:
                entry["gaps"].append(f"{job['job_id']}: {error}")
    for filename, obj in [("coverage.json", coverage), ("pins.json", pins)]:
        (args.out / filename).write_text(json.dumps(obj, indent=2, sort_keys=True))
    variants = defaultdict(set)
    for row in items.values():
        if row.get("pair_id") and "sentence" in row["fields"]:
            variants[row["pair_id"]].add(row["fields"]["sentence"])
    dest = args.out / "items.jsonl"
    with dest.with_suffix(".tmp").open("w") as stream:
        for key in sorted(items):
            row = items[key]
            if "sentence" in row["fields"]:
                sentence = row["fields"]["sentence"]
                if (
                    row["task"].startswith("gec_dala")
                    and len(row["answers"]) == 1
                    and row["answers"][0] != sentence
                ):
                    row["fields"]["correction"] = row["answers"][0]
                if row.get("pair_id"):
                    peers = variants[row["pair_id"]] - {sentence}
                    if len(peers) == 1:
                        row["fields"]["paired_variant"] = next(iter(peers))
            print(json.dumps(row, ensure_ascii=False), file=stream)
    dest.with_suffix(".tmp").replace(dest)


if __name__ == "__main__":
    main()
