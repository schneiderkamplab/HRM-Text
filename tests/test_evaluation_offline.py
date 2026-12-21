from pathlib import Path

import datasets

from evaluation import benchmarks


def test_math_cached_order_without_hub(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        raise AssertionError("Unexpected dataset lookup")

    monkeypatch.setattr(datasets.config, "HF_DATASETS_CACHE", tmp_path)
    monkeypatch.setattr(datasets, "get_dataset_config_names", unexpected)
    monkeypatch.setattr(benchmarks, "load_dataset", unexpected)
    monkeypatch.setattr(datasets.Dataset, "from_file", lambda path: Path(path).parents[2].name)
    names = "algebra counting_and_probability geometry intermediate_algebra number_theory prealgebra precalculus".split()
    for name in names:
        folder = tmp_path / "EleutherAI___hendrycks_math" / name / "0.0.0" / "21a5633873b6a120296cce3e2df9d5550074f4a3"
        folder.mkdir(parents=True)
        (folder / "hendrycks_math-test.arrow").touch()
    assert list(benchmarks._math_splits("test")) == names


def test_euroeval_new_cache_uses_only_local_snapshot(monkeypatch, tmp_path):
    import huggingface_hub
    from scripts.euroeval_offline import offline_loader

    def snapshot(repo, **kwargs):
        assert repo == "EuroEval/example"
        assert kwargs == dict(repo_type="dataset", revision="abc", local_files_only=True)
        return str(tmp_path)

    def load(path, **kwargs):
        if path == "EuroEval/example":
            raise ConnectionError("offline")
        assert path == str(tmp_path)
        return kwargs

    monkeypatch.setattr(huggingface_hub, "snapshot_download", snapshot)
    options = dict(split="test", name="subset", revision="abc")
    assert offline_loader(load)("EuroEval/example", **options) == options
