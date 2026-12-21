import json

import pytest

from scripts.merge_dfm_eval_shards import task_metrics
from scripts.ult_report import summary


@pytest.mark.parametrize(
    "task,count,key,metric",
    [
        ("ult_hellaswag_da", 2048, "hellaswag_da_scorer", "accuracy"),
        ("ult_daisy", 592, "ult_score", "exact_match/mean"),
        ("ult_angry_tweets", 1047, "ult_score", "accuracy"),
    ],
)
def test_report_supplement_rejects_partial_results(task, count, key, metric):
    samples = [{"scores": {key: {"value": 0.25}}}] * count
    assert task_metrics(task, samples)[metric] == 0.25
    with pytest.raises(ValueError):
        task_metrics(task, samples[:-1])
    with pytest.raises(ValueError):
        task_metrics(task, samples[1:] + [{"error": "failed"}])


def test_report_macro_and_missing_tasks(monkeypatch, tmp_path):
    monkeypatch.setattr(summary, "base", tmp_path)
    monkeypatch.setattr(summary, "folder", lambda k: tmp_path)
    monkeypatch.setattr(summary, "inventory", lambda: ["a01"])
    assert len(set(summary.tasks)) == 20
    assert [len(x) for x in (summary.danish, summary.english, summary.mathcode)] == [
        10,
        7,
        3,
    ]
    with pytest.raises(FileNotFoundError):
        summary.publish("a01")
    assert not (tmp_path / "scores.csv").exists()
    monkeypatch.setattr(
        summary, "read", lambda p, t: 100.0 if t in summary.danish else 0.0
    )
    summary.publish("a01")
    data = json.loads((tmp_path / "report20.json").read_text())
    assert data["Overall"] == 50 and data["Danish"] == 100


def test_chrf_scales(tmp_path):
    for task, slug, raw in [
        ("nordjyllandnews", "nordjyllandnews", 44),
        ("wmt24pp_en_da", "wmt24pp-en-da", 0.44),
    ]:
        path = tmp_path / "dfm_log_root" / task / "merged_metrics.json"
        path.parent.mkdir(parents=True)
        record = {
            "num_samples": summary.counts[task],
            "metrics": {f"dfm_eval/{slug}/chrf3pp/mean": raw},
        }
        path.write_text(json.dumps(record))
        assert summary.read(tmp_path, task) == 44
        record["num_samples"] -= 1
        path.write_text(json.dumps(record))
        with pytest.raises(ValueError):
            summary.read(tmp_path, task)
