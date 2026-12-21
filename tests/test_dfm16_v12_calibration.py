import pytest

from scripts.dfm16_v12.reviewed_tools import select
from scripts.dfm16_v12.tool_calibration import compare


def test_only_cleared_intersection_in_parent_order():
    notes = [
        {"id": i, "decision": verdict}
        for i, verdict in enumerate(["clear", "hold", "inspect", "clear", "clear"])
    ]
    assert select([3, 5, 1, 2, 0], notes) == [0, 4]
    with pytest.raises(ValueError):
        select([0], notes + notes)


def test_calibration_keeps_missing_votes_separate():
    packets = [{"id": i, "source": [1, i, 0, i]} for i in range(2)]
    notes = [{"id": 0, "decision": "hold"}, {"id": 1, "decision": "inspect"}]
    keys = [{"id": i, "retained": i == 0, "group": "ok"} for i in range(2)]
    screened = [
        {"id": i, "group": "ok", "screened": s}
        for i, s in enumerate(("retained", "format"))
    ]
    votes = {(1, 0, 0): {"a": "accept", "b": "reject"}}
    draw = {k: {"drawn": 1} for k in ("ok-accepted", "ok-held")}

    def run(ids):
        return compare(packets, notes, keys, screened, votes, draw, ids)

    report = run({0})
    assert report["direct"]["pair/accept/reject"] == {"hold": 1}
    assert report["direct"]["no_direct_votes"] == {"inspect": 1}
    assert report["sample"]["after_automatic_screens"] == {"hold": 1}
    with pytest.raises(ValueError):
        run({1})
    keys.reverse()
    with pytest.raises(ValueError):
        run({0})


def test_training_gate_uses_actual_dataset(tmp_path):
    import json

    from scripts.dfm16_v12.qualification import check_gate

    path = tmp_path / "metadata.json"
    for required, ready in ((True, True), (False, False), (True, False)):
        path.write_text(
            json.dumps({"qualification_required": required, "training_ready": ready})
        )
        if required and not ready:
            check_gate(tmp_path)
        else:
            with pytest.raises(ValueError, match="open training gate"):
                check_gate(tmp_path)


def test_inventory_checks_story_membership_and_totals():
    from scripts.dfm16_v12.qualification import EDITION, check_inventory

    header = [
        "stage",
        "response_source",
        "rows",
        "sampled_tokens",
        "response_tokens",
        "repeat",
        "eligible_rows",
    ]
    story = [EDITION, "simplestories-da-qa", "2", "20", "5", "1", "2"]
    epoch = {"rows": 2, "tokens": 20, "response_tokens": 5}
    check_inventory([header, story], [story], epoch)
    with pytest.raises(ValueError, match="story inventory"):
        check_inventory([header, story], [], epoch)
    with pytest.raises(ValueError, match="epoch inventory"):
        check_inventory([header, story], [story], epoch | {"tokens": 21})


def test_tool_hold_partition_rejects_reintroduction():
    import numpy as np

    from scripts.dfm16_v12.seal import partition

    held = np.array([(2,), (3,)], dtype=[("k", "i8")])
    before = np.zeros((1, 9), dtype="i8")
    rows = np.array([[3, 4, 5, 6, 7, 0, 9, 10]])
    after = np.vstack([before, [3, 4, 5, 6, 7, 100, 9, 109, 10]])
    partition(held, held[:1], before, after, rows, 100)
    with pytest.raises(ValueError, match="tool partition"):
        partition(held, held, before, after, rows, 100)
    with pytest.raises(ValueError, match="tool partition"):
        partition(held, held[:1], before, after, rows, 101)


def test_sealed_view_refuses_swapped_link(tmp_path):
    from pathlib import Path

    from scripts.dfm16_v12.seal import sha, verify, write

    folder = tmp_path / "candidate"
    folder.mkdir()
    original = tmp_path / "original"
    original.write_bytes(b"one")
    alias = folder / "data.npy"
    alias.symlink_to(original)
    files = {Path("data.npy"): original}
    meta = {"training_ready": False, "qualification_required": True}
    receipt = {"training_ready": False}
    write(folder / "validated.json", receipt)
    write(
        folder / "metadata.json",
        meta | {"qualification_sha256": sha(folder / "validated.json")},
    )
    verify(folder, files, receipt, meta)
    alias.unlink()
    alias.write_bytes(b"two")
    with pytest.raises(ValueError, match="data.npy"):
        verify(folder, files, receipt, meta)


def test_direct_readback_with_consecutive_gaps_and_block_boundaries():
    import numpy as np

    from scripts.dfm16_v12.final_readback import compare, lift

    rng = np.random.default_rng(16)
    for n in range(1, 45):
        old = np.arange(n)
        drop = np.flatnonzero(rng.random(n) < 0.4)
        kept = np.delete(old, drop)
        edits = kept[::2]
        positions = np.sort(rng.choice(len(kept) + 8, 8, replace=False))
        added = -np.arange(1, 9)
        new = np.empty(len(kept) + 8, dtype=old.dtype)
        new[positions] = added
        dest = np.delete(np.arange(len(new)), positions)
        assert np.array_equal(lift(np.arange(len(kept)), positions), dest)
        new[dest] = kept
        new[dest[::2]] += 1000
        compare(old, new, drop, edits, edits + 1000, positions, added, chunk=3)
        new[0] += 1
        with pytest.raises(ValueError):
            compare(old, new, drop, edits, edits + 1000, positions, added, chunk=3)


def test_assignment_history_and_duplicate(tmp_path):
    import json

    from scripts.dfm16_v12.finish import filter_history, judge

    prefix = [{"role": "assistant", "content": "bad"}]
    clean = [{"role": "assistant", "content": "ok"}]
    records = [
        [
            0,
            0,
            0,
            "ok",
            1,
            0,
            [1],
            [2],
            prefix + [{"role": "user", "content": "continue"}],
            [],
        ],
        [0, 0, 0, "ok", 2, 0, [3], [4], clean, []],
        [0, 0, 0, "ok", 3, 0, [3], [4], clean, []],
    ]
    (tmp_path / "binding-duplicates.json").write_text('{"matches":[]}')
    (tmp_path / "staged.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records)
    )
    filter_history(tmp_path, {judge.digest([prefix, []])})
    assert json.loads((tmp_path / "binding-candidates.jsonl").read_text()) == records[1]
    assert json.loads((tmp_path / "binding-filter.json").read_text())["counts"] == {
        "candidate": 1,
        "history": 1,
        "duplicate": 1,
    }


def test_manifest_refuses_file_and_membership_drift(tmp_path, monkeypatch):
    from scripts.dfm16_v12 import manifest

    path = tmp_path / "input"
    path.write_text("test data")
    files = [path]
    monkeypatch.setattr(manifest, "collect", lambda: files)
    monkeypatch.setattr(manifest, "MANIFEST", tmp_path / "SHA256SUMS")
    manifest.main(False)
    manifest.main(True)
    with pytest.raises(FileExistsError):
        manifest.main(False)
    path.write_text("changed")
    with pytest.raises(ValueError):
        manifest.main(True)
    files.clear()
    with pytest.raises(ValueError):
        manifest.main(True)


def test_rewrite_notes_require_exact_published_version():
    from scripts.dfm16_v12.story_final import reconcile

    edited = [{"id": "a", "text": "fixed"}, {"id": "b", "text": "held"}]
    notes = ["a\tchecked ending"]
    assert set(reconcile(edited[:1], edited, notes)) == {"a"}
    with pytest.raises(ValueError):
        reconcile([{"id": "a", "text": "old"}], edited, notes)
    with pytest.raises(ValueError):
        reconcile(edited, edited, notes)
