import pytest

from scripts.dfm16_quota import early


@pytest.mark.parametrize(
    "lines",
    [
        ["1 pass ok"],
        ["0 pass ok", "0 pass ok"],
        ["0 edit missing"],
        ["0 edit unmatched|a"],
        ["0 edit unchanged|a|a"],
        ["0 hold extra|a|b"],
    ],
)
def test_bad_proposals(lines):
    with pytest.raises(ValueError):
        early.parse(lines, [], 0)


def test_provisional_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(early, "HERE", tmp_path)
    monkeypatch.setattr(early, "read", lambda _: [])
    monkeypatch.setattr(early, "pending", lambda l, i: [(0, {}), (2, {}), (3, {})])
    (tmp_path / "early-en-00000.txt").write_text("0 pass a\n1 pass b\n2 hold c\n")
    (tmp_path / "notes.tsv").write_text("en 0 pass a\nda 2 hold x\n")
    assert early.ready("en", 0) == ["2 hold c"]
