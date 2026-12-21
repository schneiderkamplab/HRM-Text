import pytest

from scripts.dfm16_quota import missing_da


@pytest.mark.parametrize("manual", ["pass", "edit"])
def test_missing_idiom_allows_new_draft_only(manual):
    row = {
        "lang": "da",
        "manual": manual,
        "votes": [[None, "accept"], ["accept", "accept"]],
    }
    assert missing_da.eligible(row)
    assert not missing_da.eligible({**row, "lang": "en"})
    assert not missing_da.eligible({**row, "manual": "hold"})
    for votes in (
        [["accept", "accept"], ["accept", "accept"]],
        [[None, "accept"], ["accept", "reject"]],
        [[None, "reject"], ["accept", "accept"]],
        [[None, "accept"], [None, "accept"]],
    ):
        assert not missing_da.eligible({**row, "votes": votes})


def test_standard_production_review_axes_and_prompts():
    assert list(missing_da.jobs([])) == list(
        missing_da.s.jobs(missing_da.ROOT, [], "da")
    )
