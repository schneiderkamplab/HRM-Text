"""Score only paired IDs. Run in the euroeval environment."""

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from euroeval import dataset_configs as dc
from euroeval.data_models import GenerativeModelOutput
from euroeval.task_group_utils import sequence_classification as sc
from euroeval.task_group_utils import token_classification as tc

HOME = Path("data/dfm16/quality-revision/replay")
TAGS = ("base", "50", "100", "150", "200")


def spans(tags):
    result = []
    for i, tag in enumerate(tags):
        if tag.lower() == "o":
            continue
        prefix, kind = tag.lower().split("-", 1)
        if prefix == "i" and result and result[-1][0] == kind and result[-1][2] == i:
            result[-1][2] += 1
        else:
            result.append([kind, i, i + 1])
    return set(map(tuple, result))


def score(group, outputs, cfg):
    counts = Counter()
    matrix = Counter()
    for r in group:
        record = outputs[r["id"]]
        text = record["output"]
        try:
            value = json.loads(text)
        except ValueError:
            value = None
        counts["n"] += 1
        counts["cap_without_eos"] += len(record["tokens"]) == r[
            "max_tokens"
        ] and not set(record["tokens"]).intersection((2, 4, 15))
        mo = GenerativeModelOutput(sequences=[text])
        ref = r["ref"]
        if "tokens" in ref:
            pred = spans(
                tc.extract_labels_from_generation({"tokens": [ref["tokens"]]}, mo, cfg)[
                    0
                ]
            )
            gold = spans(ref["labels"])
            valid = (
                isinstance(value, dict)
                and set(value) == set(cfg.prompt_label_mapping.values())
                and all(
                    isinstance(v, list) and all(isinstance(s, str) for s in v)
                    for v in value.values()
                )
            )
            counts.update(tp=len(pred & gold), fp=len(pred - gold), fn=len(gold - pred))
            for kind, b, e in gold:
                matrix[
                    kind, next((k for k, x, y in pred if (b, e) == (x, y)), "missing")
                ] += 1
            for kind, b, e in pred:
                if not any((x, y) == (b, e) for _, x, y in gold):
                    matrix["spurious", kind] += 1
        else:
            gold = cfg.prompt_label_mapping[ref["label"]]
            pred = sc.extract_labels_from_generation(
                {"prompt": [r["prompt"]]},
                mo,
                cfg,
                SimpleNamespace(model_id="Prelude"),
                False,
            )[0]
            valid = (
                isinstance(value, dict)
                and set(value) == {"label"}
                and value["label"] in cfg.prompt_label_mapping.values()
            )
            matrix[gold, pred] += 1
        counts["valid_schema"] += valid
        counts["exact"] += gold == pred
    labels = {x for pair in matrix for x in pair} - {"missing", "spurious"}
    metrics = {}
    for label in labels:
        tp = matrix[label, label]
        predicted = sum(n for (_, p), n in matrix.items() if p == label)
        actual = sum(n for (g, _), n in matrix.items() if g == label)
        metrics[label] = {
            "predicted": predicted,
            "actual": actual,
            "precision": tp / predicted if predicted else None,
            "recall": tp / actual if actual else None,
        }
    return {
        "counts": counts,
        "confusion": [[g, p, n] for (g, p), n in matrix.items()],
        "classes": metrics,
    }


def main():
    configs = {v.name: v for v in vars(dc).values() if isinstance(v, dc.DatasetConfig)}
    groups = json.loads((HOME / "items.json").read_text())
    outputs = {}
    for tag in TAGS:
        with (HOME / (tag + ".jsonl")).open() as f:
            rows = [json.loads(line) for line in f if line.endswith("\n")]
        outputs[tag] = {r["id"]: r for r in rows}
        if len(outputs[tag]) != len(rows):
            raise ValueError(tag)
    paired = set.intersection(*(set(d) for d in outputs.values()))
    report = {}
    for group in groups:
        task = group[0]["task"]
        rows = [r for r in group if r["id"] in paired]
        report[task] = {
            "available": len(group),
            "paired": len(rows),
            "scores": {t: score(rows, d, configs[task]) for t, d in outputs.items()}
            if rows
            else {},
        }
    tmp = HOME / "scores.tmp"
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    tmp.replace(HOME / "scores.json")
    return len(paired), sum(map(len, groups))


if __name__ == "__main__":
    import sys
    import time

    while True:
        paired, expected = main()
        print(paired, expected, flush=True)
        if paired == expected or "--watch" not in sys.argv:
            break
        files = [HOME / (tag + ".jsonl") for tag in TAGS]
        if time.time() - max(p.stat().st_mtime for p in files) > 1800:
            raise RuntimeError("No replay progress in 30 minutes")
        time.sleep(120)
