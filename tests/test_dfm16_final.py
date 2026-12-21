from copy import deepcopy

import pytest

from scripts.dfm16_final.edition import unique
from scripts.dfm16_final.overlap import norm
from scripts.dfm16_final.select import SOURCE, disposition


def match(e):
    return e, {"source": SOURCE, "coord": [1, 2, 3, 4], "matches": ["exercise"]}


def test_only_single_consistent_live_source_per_epoch():
    data = [match(e) for e in range(3)]
    assert disposition(data) == "swap"
    assert disposition([]) == "no live source"
    assert disposition(data[:2]) == "ambiguous"
    assert disposition(data + [match(2)]) == "ambiguous"
    data[2][1]["matches"].append("different")
    assert disposition(data) == "ambiguous"
    data[2] = match(2)
    data[2][1]["coord"][1] += 1
    assert disposition(data) == "ambiguous"
    data[2][1]["source"] = "dfm12-dala-fo"
    assert disposition(data) == "other source overlap"


@pytest.mark.parametrize("key", ["id", "family", "messages"])
def test_distinct_examples(key):
    a = {
        "id": "a",
        "family": "x",
        "messages": [{"content": "First request"}],
        "group": "exercise",
    }
    b = {
        "id": "b",
        "family": "y",
        "messages": [{"content": "Second request"}],
        "group": "exercise",
    }
    unique([a, b])
    b[key] = deepcopy(a[key])
    with pytest.raises(ValueError, match="duplicate"):
        unique([a, b])


def test_exclude_quarantined_stories():
    with pytest.raises(ValueError, match="quarantine"):
        unique(
            [
                {
                    "id": "a",
                    "family": "x",
                    "messages": [{"content": "Request"}],
                    "group": "story",
                }
            ]
        )


def test_preserve_faroese_letters():
    assert norm("  Í\n FØROYUM ") == "í føroyum"
    assert norm("við") != norm("vid")


def test_floor_rejects_split_boundary(tmp_path, monkeypatch):
    import json

    import numpy as np

    from scripts.dfm16_final import floor

    monkeypatch.setattr(floor, "DEST", tmp_path)
    folder = tmp_path / "epoch_0"
    folder.mkdir()
    (folder / "review.json").write_text(json.dumps({"rows": 1}))
    for k, n in zip(floor.FIELDS, [9, 2, 11, 1], strict=True):
        np.save(folder / (k + ".npy"), np.array([n], dtype=np.uint64))
    with pytest.raises(ValueError, match="span"):
        floor.epoch(0, None, None, 10, 20)


def test_seal_refuses_occupied_path(tmp_path, monkeypatch):
    from scripts.dfm16_final import seal

    monkeypatch.setattr(seal, "FINAL", tmp_path)
    monkeypatch.setattr(seal, "receipt", dict)
    monkeypatch.setattr("sys.argv", ["seal"])
    with pytest.raises(FileExistsError):
        seal.main()
    assert not list(tmp_path.iterdir())
