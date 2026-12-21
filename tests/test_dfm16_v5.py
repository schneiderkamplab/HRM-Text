import hashlib
import json

import numpy as np
import pytest

from scripts.dfm16_v5.controls import controls
from scripts.dfm16_v5.leaks import find
from scripts.dfm16_v5.patches import checked, independent
from scripts.dfm16_v5.policy import leak, trusted
from scripts.dfm16_v5.repair import canonical
from split_tokens import SplitTokens


def parts(tmp_path):
    base = np.array([9, 8, 7], dtype=np.uint32)
    suffix = np.array([6, 5], dtype=base.dtype)
    for k, data in [("base", base), ("suffix", suffix)]:
        np.save(tmp_path / f"tokens.{k}.npy", data)
    (tmp_path / "tokens.parts.json").write_text(
        json.dumps(
            {
                "format": "base-suffix-v1",
                "base_length": 3,
                "suffix_length": 2,
                "dtype": base.dtype.str,
                "suffix_sha256": hashlib.sha256(suffix).hexdigest(),
            }
        )
    )


def test_storage(tmp_path):
    parts(tmp_path)
    x = SplitTokens(tmp_path)
    assert x[0:2].tolist() == [9, 8]
    assert x[np.uint64(3) : np.uint64(5)].tolist() == [6, 5]
    with pytest.raises(IndexError):
        x[2:4]
    with pytest.raises(IndexError):
        x[4:6]
    np.save(tmp_path / "tokens.suffix.npy", np.array([6, 7], dtype=np.uint32))
    with pytest.raises(ValueError):
        SplitTokens(tmp_path)


def test_loader_guard_and_parts(tmp_path):
    from dataset_new import V1Dataset, V1DatasetConfig

    parts(tmp_path)
    cfg = V1DatasetConfig(
        seed=5,
        dataset_path=str(tmp_path),
        batch_max_length=8,
        drop_last_batch=False,
        target_only=True,
        rank=0,
        num_replicas=1,
    )
    meta = {
        "tokenizer_info": {"vocab_size": 256},
        "max_seq_len": 8,
        "total_length": 5,
        "qualification_required": True,
        "training_ready": False,
    }
    path = tmp_path / "metadata.json"
    path.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="qualification"):
        V1Dataset(cfg)
    # This is an isolated five-token fixture.
    path.write_text(json.dumps(dict(meta, training_ready=True)))
    folder = tmp_path / "epoch_0"
    folder.mkdir()
    for name, n in zip(
        ("inst_start", "inst_len", "resp_start", "resp_len"), (0, 3, 3, 2), strict=True
    ):
        np.save(folder / f"{name}.npy", np.array([n], dtype=np.uint64))
    ds = V1Dataset(cfg)
    ds._load_dataset_before_epoch_begin()
    assert ds._data[3:5].tolist() == [6, 5]
    (tmp_path / "tokens.parts.json").unlink()
    np.save(tmp_path / "tokens.npy", np.arange(5))
    ds = V1Dataset(cfg)
    ds._load_dataset_before_epoch_begin()
    assert ds._data[3:5].tolist() == [3, 4]


def test_controls_and_threshold():
    data = controls()
    assert len({k for k, _, _ in data}) == 152
    assert all(set(p) == {"standard", "dialogue"} for _, _, p in data)
    x = {
        "calibration_accept": 3,
        "calibration_reject": 3,
        "holdout_accept": 16,
        "holdout_reject": 16,
    }
    assert trusted(x)
    for k, value in x.items():
        assert not trusted({**x, k: value - 1})


def test_exact_edit_only():
    before = "Hvis du har ein stor bestilling til rådighet."
    after = "Dersom du har ei stor bestilling til rådvelde."
    assert canonical(before) == independent(before) == after
    r = {"id": "foo", "messages": [{"content": before}]}
    proposal = {
        "edits": [
            {"turn": 0, "line": 0, "before": before, "generation": {"decision": after}}
        ]
    }
    assert checked(r, proposal)
    proposal["edits"][0]["generation"]["decision"] = after + " Extra"
    assert not checked(r, proposal)


def test_marker_selection():
    assert not list(
        find(
            "openhermes",
            "de",
            "assistant",
            '```json\n{"x":"x","assistant":"example"}\n```',
        )
    )
    assert not leak({"reason": "role", "marker": "<User>"})
    assert (
        leak(
            {
                "reason": "field",
                "marker": '", "assistant_response":',
                "task": "math-code",
            }
        )
        == "export"
    )


def test_boxed_instructions():
    from scripts.dfm16_v5.formatting import trim

    assert trim(r"Answer \boxed{number}]") == r"Answer \boxed{number}"
    assert trim(r"Answer \boxed{number}]<turn|>") == r"Answer \boxed{number}<turn|>"
    for s in [
        r"Use [\boxed{number}]",
        r"Use [3] then \boxed{number}]",
        r"Answer \boxed{number}] in brackets",
        r"\boxed{3}\]",
    ]:
        assert trim(s) == s
