import pytest

from scripts.dfm16_quota import paired_receipt as pair


def setup_batches(monkeypatch, tmp_path, manual="edit", parent="b"):
    monkeypatch.setattr(pair, "BOOK", tmp_path)
    monkeypatch.setattr(pair.s.old.build, "eligible", lambda *_: "edited")

    def reconcile(paths, tag):
        yield (
            {},
            {
                "parent": "a" if tag == "patch1" else parent,
                "manual": manual if tag == "patch1" else "pass",
                "votes": [],
            },
        )

    monkeypatch.setattr(pair.linebatch, "reconcile", reconcile)


def test_empty_decisions_retained(monkeypatch, tmp_path):
    setup_batches(monkeypatch, tmp_path)
    paths = []
    rows = [r for _, r in pair.combined(paths, "patch1", "patch2")]
    assert [(r["batch"], r["manual"]) for r in rows] == [
        ("patch1", "edit"),
        ("patch2", "pass"),
    ]
    assert paths[0].name == "paired_receipt.py"


@pytest.mark.parametrize(
    "manual,parent,reason", [("pass", "b", "eligible"), ("edit", "a", "duplicate")]
)
def test_bad_pair(monkeypatch, tmp_path, manual, parent, reason):
    setup_batches(monkeypatch, tmp_path, manual, parent)
    with pytest.raises(ValueError, match=reason):
        list(pair.combined([], "patch1", "patch2"))


def test_previously_carried_batch(monkeypatch, tmp_path):
    setup_batches(monkeypatch, tmp_path)
    (tmp_path / "00001.jsonl").write_text('{"folder":"patch3"}\n')
    (tmp_path / "patch3").mkdir()
    (tmp_path / "patch3" / "ledger.jsonl").write_text('{"batch":"patch1"}\n')
    with pytest.raises(ValueError, match="already recorded"):
        pair.main("patch1", "patch2")
