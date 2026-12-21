"""Inspect tasks supplementing the standard production catalog for Mimir Tables 2–4."""

import importlib.util
import json
import random
from pathlib import Path
import pyarrow.parquet as pq
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.scorer import Score, mean, scorer
from inspect_ai.solver import generate
from dfm_evals.tasks import summarization as sm

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "logs/diagnostics/4danial-supplement-20261119"


def load_module(file):
    spec = importlib.util.spec_from_file_location("ult_" + file.stem, file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@scorer(metrics=[mean()])
def ult_score(kind):
    mod = load_module(FROZEN / (kind + ".py"))

    async def score(state, target):
        text = state.output.completion.strip()
        if kind == "daisy":
            value = mod.score_prediction(text.replace("\n", " "), [target.text])[
                "exact_match"
            ]
        else:
            value = mod._extract_label(text) == target.text
        return Score(value=float(value), answer=text)

    return score


@task
def report_danish(kind: str, num_shards: int = 1, shard_index: int = 0):
    assert (num_shards, shard_index) == (1, 0)
    if kind == "hellaswag_da":
        result = load_module(ROOT.parent / "HRM-test/hellaswag_da.py").hellaswag_da()
        assert len(result.dataset) == 2048
        return result
    rows = json.loads((FROZEN / (kind + ".json")).read_text())
    assert len(rows) == {"angry_tweets": 1047, "daisy": 592}[kind]
    samples = [
        Sample(id=str(x["id"]), input=x["prompt"], target=x["target"]) for x in rows
    ]
    return Task(
        dataset=MemoryDataset(samples, name=kind),
        solver=generate(
            max_tokens=16 if kind == "angry_tweets" else 100, temperature=0
        ),
        scorer=ult_score(kind),
    )


@task
def report_summary(kind: str, num_shards: int = 1, shard_index: int = 0):
    gov = kind == "govreport"
    if gov:
        rows = list(
            sm._load_hf_records(
                dataset_id=sm.DEFAULT_GOVREPORT_DATASET_ID,
                config=sm.DEFAULT_GOVREPORT_CONFIG,
                split="test",
            )
        )
        assert len(rows) == 973
    else:
        folder = (
            Path.home()
            / ".cache/huggingface/hub/datasets--alexandrainst--nordjylland-news-summarization/snapshots/a7b9fe912984f4f6e2b74a5387f3e9afc097500d/data"
        )
        rows = [
            row
            for f in sorted(folder.glob("test-*.parquet"))
            for row in pq.read_table(f).to_pylist()
        ]
    random.Random(4242).shuffle(rows)
    assert len(rows) >= 500
    samples = []
    for i, r in enumerate(rows[:500]):
        prompt = (
            sm.GOVREPORT_PROMPT_TEMPLATE if gov else sm.NORDJYLLANDNEWS_PROMPT_TEMPLATE
        )
        samples.append(
            Sample(
                id=str(i),
                input=prompt.replace(
                    "{{document}}", r["report"][:7000] if gov else r["text"]
                ),
                target=[r["summary"]],
            )
        )
    return Task(
        dataset=sm.shard_samples(
            samples=samples,
            name=kind,
            location=kind,
            num_shards=num_shards,
            shard_index=shard_index,
        ),
        solver=[generate(max_tokens=512 if gov else 256, temperature=0)],
        scorer=[
            sm.summarization_scorer(
                include_bertscore=False,
                bertscore_model="xlm-roberta-large",
                bertscore_lang="en" if gov else "da",
                bertscore_device="cpu",
            )
        ],
    )
