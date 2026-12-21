"""Additional adapters for the combined DFM15 registry manifest."""

import hashlib
import json
import re
import zipfile

import ahocorasick
from pyarrow import ipc


def inspect_rows(directory, name):
    (path,) = directory.glob("inspect/*.eval")
    with zipfile.ZipFile(path) as archive:
        header = json.loads(archive.read("header.json"))
        if header["status"] != "success":
            raise ValueError(f"incomplete Inspect run {path}")
        count = 0
        seen = set()
        for member in archive.namelist():
            if not member.startswith("samples/") or not member.endswith(".json"):
                continue
            row = json.loads(archive.read(member))
            count += 1
            seen.add(str(row["id"]))
            meta = row.get("metadata") or {}
            prompt = row["input"]
            if isinstance(prompt, list):
                messages = [m.get("content") for m in prompt if m.get("role") == "user"]
                if not messages or not isinstance(messages[-1], str):
                    raise ValueError("unresolved structured Inspect prompt")
                prompt = messages[-1]
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("missing textual Inspect input")
            if "dala" in name:
                fields = {"sentence": prompt.split("\n\n", 1)[1]}
            else:
                fields = {"prompt": prompt}
            target = row["target"]
            yield {
                "id": str(row["id"]),
                "fields": fields,
                "split": meta.get("split", header["eval"]["task_args"].get("split")),
                "use": "scored",
                "language": meta.get("language"),
                "choices": row.get("choices") or [],
                "dataset": meta.get(
                    "source_dataset", header["eval"]["dataset"].get("location")
                ),
                "revision": meta.get("source_revision"),
                "answers": target if isinstance(target, list) else [target],
            }
        if (
            count != header["results"]["completed_samples"]
            or len(seen) != header["eval"]["dataset"]["samples"]
        ):
            raise ValueError("Inspect sample count mismatch")


def standard(directory, name):
    (path,) = directory.glob(f"generations/*/{name}.generations.jsonl")
    count = 0
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            truth = row["ground_truth"]
            choices = []
            if name == "DROP":
                fields = {k: truth[k] for k in ("passage", "question")}
                answers = truth["answers"]
            elif name in {"GSM8k", "MATH"}:
                fields, answers = {"question": row["prompt"]}, [str(truth)]
            else:
                prompt = row["prompt"].split("\n\n", 1)[1]
                blocks = re.split(r"\nAnswer: ([A-Z])\n\n", prompt)
                for i in range(0, len(blocks), 2):
                    rendered = blocks[i].removesuffix("\nAnswer:")
                    parts = re.split(r"\n[A-Z]\. ", rendered)
                    stem, choices = parts[0], parts[1:]
                    fields = {"question": stem}
                    if name in ("BoolQ", "HellaSwag") and "\nQuestion: " in stem:
                        context, question = stem.rsplit("\nQuestion: ", 1)
                        fields = (
                            {"context": context, "question": question}
                            if name == "BoolQ"
                            else {"context": context}
                        )
                    scored = i == len(blocks) - 1
                    gold = truth["gold"] if scored else blocks[i + 1]
                    choice_index = ord(gold) - 65
                    answers = (
                        [choices[choice_index]]
                        if 0 <= choice_index < len(choices)
                        else []
                    )
                    if not scored:
                        yield {
                            "id": hashlib.sha256(rendered.encode()).hexdigest(),
                            "fields": fields,
                            "choices": choices,
                            "answers": answers,
                            "use": "demonstration",
                            "split": "validation" if name == "ARC" else "train",
                            "language": "en",
                        }
            yield {
                "id": f"{path.parent.name}:{row['index']}",
                "fields": fields,
                "choices": choices,
                "answers": answers,
                "use": "scored",
                "split": (
                    "validation"
                    if name in ("DROP", "Winogrande", "HellaSwag", "BoolQ")
                    else "test"
                ),
                "language": "en",
            }
            count += 1
    (log,) = directory.glob(f"{name}_shard*.log")
    sizes = [
        int(n)
        for n in re.findall(
            r"Running generation batch \(Size: (\d+)\)", log.read_text()
        )
    ]
    if sum(sizes) != count:
        raise ValueError(f"runner batch sizes {sizes} differ from {count} generations")


def euro_rows(directory, name):
    receipt = json.loads((directory / "euroeval_benchmark_results.jsonl").read_text())
    if (
        directory / "scored_predictions.jsonl"
    ).exists() and "num_generated_examples" in receipt:
        with (directory / "scored_predictions.jsonl").open() as stream:
            predictions = list(map(json.loads, stream))
        if len(predictions) != receipt["num_generated_examples"] or any(
            r["error"] for r in predictions
        ):
            raise ValueError("unreconciled IFEval scored predictions")
        for r in predictions:
            yield {
                "id": str(r["idx"]),
                "fields": {"prompt": r["prompt"]},
                "use": "scored",
                "split": "test",
                "dataset": receipt["source"],
                "language": receipt["language"],
                "answers": [],
                "constraints": r["target_text"],
            }
        return
    details = receipt["eval_library"]["additional_details"]
    if details["dataset"] != name or details.get("few_shot") not in ("false", None):
        raise ValueError("unresolved EuroEval edition or demonstrations")
    split = "val" if details.get("validation_split") == "true" else "test"
    (path,) = directory.glob(f"cache/*/*/*/*/*-{split}.arrow")
    rows = ipc.open_stream(str(path)).read_all().to_pylist()
    fields = []
    machine = ahocorasick.Automaton()
    for row in rows:
        if details["task"] == "named-entity-recognition" and isinstance(
            row.get("tokens"), list
        ):
            row["text"] = " ".join(row["tokens"])
        names = (
            ("context", "question")
            if isinstance(row.get("context"), str)
            and isinstance(row.get("question"), str)
            else ("text",)
        )
        if details["task"] == "tool-calling":
            names = ("question",)
        current = {
            k: row[k] for k in names if isinstance(row.get(k), str) and row[k].strip()
        }

        fields.append(current)
        for value in current.values():
            needle = " ".join(value.split())
            machine.add_word(needle, needle)
    machine.make_automaton()
    seen = set()
    with (directory / "proxy_payloads.jsonl").open() as stream:
        for line in stream:
            payload = json.loads(line).get("outgoing", {})
            for msg in payload.get("messages", []):
                if msg["role"] == "user" and isinstance(msg["content"], str):
                    observed = {
                        v for _, v in machine.iter(" ".join(msg["content"].split()))
                    }
                    if observed:
                        seen.add(frozenset(observed))
    for i, (row, current) in enumerate(zip(rows, fields)):
        required = {" ".join(value.split()) for value in current.values()}
        if not required or not any(required <= group for group in seen):
            yield {
                "unresolved": f"{split} row {i}/{len(rows)} has empty or unverified prompt",
                "id": str(i),
            }
            continue
        target = row.get(
            "answers", row.get("target_text", row.get("label", row.get("labels")))
        )
        if isinstance(target, dict):
            target = target.get("text", [])
        yield {
            "id": f"{i}/{row.get('id',i)}",
            "fields": current,
            "use": "scored",
            "split": split,
            "language": ",".join(json.loads(details["languages"])),
            "dataset": path.parents[3].name,
            "revision": path.parent.name,
            "answers": target if isinstance(target, list) else [target],
        }
