import numpy as np
import pytest

from scripts.dfm16_v12.consolidate import project, remove_positions


def test_recoveries_preserve_every_surviving_rank():
    rng = np.random.default_rng(16)
    for n in range(1, 200):
        base = np.arange(n)
        old = base[rng.random(n) < 0.45]
        current = old[rng.random(len(old)) < 0.35]
        before = np.delete(base, old)
        after = np.delete(base, current)
        ranks = np.arange(len(before))
        assert np.array_equal(after[project(old, current, ranks)], before)
        removed = ranks[rng.random(len(ranks)) < 0.25]
        keep = np.delete(ranks, removed)
        drops = project(old, current, removed)
        adjusted = remove_positions(project(old, current, keep), drops)
        assert np.array_equal(np.delete(after, drops)[adjusted], before[keep])


def test_reject_new_drops_and_protected_overlaps():
    with pytest.raises(ValueError, match="new tool"):
        project(np.array([1]), np.array([3]), np.array([0]))
    with pytest.raises(ValueError, match="unordered"):
        project(np.array([2, 1]), np.array([1]), np.array([0]))
    with pytest.raises(ValueError, match="protected"):
        remove_positions(np.array([1, 3]), np.array([3]))


def test_readback_across_block_boundary():
    import hashlib

    from scripts.dfm16_v12.trial_readback import without

    data = np.arange(2000004, dtype=np.int32)
    skip = np.array([0, 1999999, 2000000, 2000003])
    assert without(data, skip) == hashlib.sha256(np.delete(data, skip)).hexdigest()
    with pytest.raises(ValueError):
        without(data, np.array([1, 1]))


def test_trial_rejects_lost_tail_and_repeated_update():
    from scripts.dfm16_v12.trial_check import check_packing

    epoch = {"epoch": 1, "rows": 9, "tokens": 100}
    info = {
        "epoch": 1,
        "rows": 9,
        "microbatches": 5,
        "tail_microbatches": 1,
        "updates": 3,
        "autoregressive_tokens": 91,
    }
    updates = np.array([[4, 30], [8, 80], [9, 91]])
    check_packing(info, updates, epoch)
    with pytest.raises(ValueError):
        check_packing(info, updates[:-1], epoch)
    with pytest.raises(ValueError):
        check_packing(info, updates[[0, 0, 2]], epoch)


def test_label_overlay_uses_each_epoch_order_and_verifies_original():
    from scripts.dfm16_v12.label_overlay import positions

    rows = np.array(
        [
            [10, 4, 14, 7, 100, 4, 5, 0, 1, 0],
            [30, 2, 32, 6, 109, 2, 4, 1, 0, 1],
        ]
    )
    ids, values = positions(rows, 1, rows[::-1, :4].T)
    assert ids.tolist() == [0, 1]
    assert values.tolist() == [[109, 2, 111, 4], [100, 4, 104, 5]]
    with pytest.raises(ValueError):
        positions(rows, 1, rows[:, :4].T)
    rows[0, 8] = 0
    with pytest.raises(ValueError):
        positions(rows, 1, rows[:, :4].T)


def test_overlay_readback_catches_repaired_row_movement(tmp_path, monkeypatch):
    from scripts.dfm16_v12 import trial_readback as reader

    base = tmp_path / "base"
    current = tmp_path / "trial"
    old = [[0, 1, 1, 2], [3, 1, 4, 2], [6, 1, 7, 2], [9, 1, 10, 2]]
    new = [old[0], [15, 1, 16, 1], [12, 1, 13, 2], old[3]]
    for root, values, category in (
        (base, old, [0, 1, 2, 3]),
        (current, new, [0, 2, 4, 3]),
    ):
        folder = root / "epoch_0"
        folder.mkdir(parents=True)
        for k, v in zip(reader.FIELDS, np.array(values).T, strict=True):
            np.save(folder / (k + ".npy"), v)
        np.save(folder / "category_id.npy", category)
        np.save(folder / "insertions.npy", [[3, 77]])
        (folder / "review.json").write_text(
            '{"rows":4,"tokens":12,"response_tokens":8}'
            if root == base
            else '{"rows":4,"tokens":11,"response_tokens":7}'
        )
    monkeypatch.setattr(reader, "BASE", base)
    np.save(base / "tokens.base.npy", np.arange(12))
    np.save(base / "tokens.suffix.npy", np.array([]))
    proof = {"epochs": [{"indices": [1], "tokens": 3, "labels": 2}]}
    patch = np.array([[7, 0, 0, 0, 0, 0, 1, 2]])
    labels = np.array([[6, 1, 7, 2, 0, 1, 1, 2, 1, 0]])
    assert reader.verify_epoch(0, current, proof, patch, labels)["label_repairs"] == 1
    for field in reader.FIELDS:
        path = current / "epoch_0" / (field + ".npy")
        np.save(path, np.load(path)[[1, 0, 2, 3]])
    with pytest.raises(ValueError, match="repair order"):
        reader.verify_epoch(0, current, proof, patch, labels)


def test_inventory_lookup_requires_unambiguous_projected_ranges():
    from scripts.dfm16_v12.consolidate import source_lookup

    lookup = source_lookup({"silo": [30, 40], "dfm12": [10, 20], "ultra": [20, 25]})
    assert lookup(np.uint64(10)) == "dfm12"
    assert lookup(19) == "dfm12"
    assert lookup(20) == "ultra"
    assert lookup(39) == "silo"
    for offset in [0, 9, 25, 29, 40]:
        with pytest.raises(ValueError, match="unmapped"):
            lookup(offset)
    with pytest.raises(ValueError, match="ambiguous"):
        source_lookup({"dfm12": [10, 20], "silo": [19, 23]})
