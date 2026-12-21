import pytest

from scripts.dfm16_quota import reserve_edit as r


def test_window_requires_complete_ordered_decisions():
    rows = {2: ({"id": "p"}, []), 5: ({"id": "q"}, [])}
    first = "2 pass Specific detail."
    second = "5 hold Inconsistent."
    assert len(r.edits(rows, [first, second])) == 2
    for bad in (
        [first],
        [second, first],
        [first, first],
        ["2 edit No changes.", second],
        [first, "5 pass Changed.|a|b"],
    ):
        with pytest.raises(ValueError):
            r.edits(rows, bad)


def test_separate_reserve_review(monkeypatch):
    draft = {"id": "p", "author": "original", "messages": [{"content": "a"}]}
    rows = {3: (draft, [["accept", "accept"]] * 2)}
    monkeypatch.setattr(r.s, "flags", lambda p: [])
    monkeypatch.setattr(r, "apply", lambda p, changes: [{"content": "b"}])
    _, candidate, label, _, _ = r.edits(rows, ["3 edit Continuity.|a|b"])[0]
    assert candidate["parent"] == "p" and candidate["id"] != "p"
    assert draft["messages"][0]["content"] == "a"
    assert label == "edit"
    monkeypatch.setattr(r.s, "flags", lambda p: ["hint"])
    with pytest.raises(ValueError):
        r.edits(rows, ["3 edit Continuity.|a|b"])
