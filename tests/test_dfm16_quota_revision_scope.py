import pytest

from scripts.dfm16_quota.revision_scope import preview


def test_repeated_scope_includes_opening_request_and_answer():
    turns = ["his explanation", "text", "question", "his explanation"]
    edits = ["his explanation", "his claim", "claim", "account"]
    assert list(preview(turns, edits)) == [
        ("his explanation", {"request": 1, "answer": 1}),
        ("claim", {"request": 1, "answer": 1}),
    ]
    assert turns[0] == "his explanation"


def test_repeated_match_inside_one_turn():
    assert list(preview(["q", "x x", "f", "a"], ["x", "y"])) == [
        ("x", {"story": 2})
    ]


@pytest.mark.parametrize("edits", [["x"], ["x", "x"], ["", "a"], ["z", "a"]])
def test_invalid_edits(edits):
    with pytest.raises(ValueError):
        list(preview(["q", "x", "f", "a"], edits))
