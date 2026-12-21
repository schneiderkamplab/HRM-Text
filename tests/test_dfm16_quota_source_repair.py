import pytest

from scripts.dfm16_quota.source_repair import revise

P = {
    "language": "da",
    "seed_id": "da-30096",
    "id": "a",
    "seed_sha": "seed",
    "messages": [{"content": "hej"}],
}
ROW = {"lang": "da", "index": 30096, "id": "a", "parent": "seed", "action": "edit"}


def test_new_identity_and_original_intact():
    out = revise(P, ROW, ["hej", "hej igen"])
    assert out["parent"] == "a" and out["id"] != "a"
    assert out["messages"][0]["content"] == "hej igen"
    assert P["messages"][0]["content"] == "hej"


@pytest.mark.parametrize(
    "change",
    [
        {"action": "selected"},
        {"action": "hold"},
        {"parent": "other"},
        {"id": "b"},
        {"index": 30095},
        {"lang": "en"},
    ],
)
def test_parent_checks(change):
    with pytest.raises(ValueError):
        revise(P, {**ROW, **change}, ["hej", "hej igen"])


@pytest.mark.parametrize(
    "edits", [[], ["hej", ""], ["hej", "hej"], ["hey", "hej"], ["hej"]]
)
def test_invalid_edits(edits):
    with pytest.raises(ValueError):
        revise(P, ROW, edits)
