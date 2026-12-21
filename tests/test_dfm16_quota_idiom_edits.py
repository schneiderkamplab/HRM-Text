"""A single unresolved language vote permits editing only, never admission."""

import pytest

from scripts.dfm16_quota.idiom_edits import eligible


def candidate():
    return {
        "lang": "da",
        "manual": "pass",
        "action": "review-disagreement",
        "votes": [["reject", "accept"], ["accept", "accept"]],
    }


@pytest.mark.parametrize(
    "idiom",
    [["accept", None], [None, "accept"], ["reject", "accept"], ["accept", "reject"]],
)
def test_one_unresolved_idiom_vote(idiom):
    row = candidate()
    row["votes"][0] = idiom
    assert eligible(row)


@pytest.mark.parametrize(
    "change",
    [
        {"lang": "en"},
        {"action": "selected"},
        {"manual": "edit"},
        {"votes": [["accept", "accept"], ["accept", "accept"]]},
        {"votes": [[None, "reject"], ["accept", "accept"]]},
        {"votes": [["accept", "reject"], ["accept", None]]},
        {"votes": [["accept", "reject"], ["reject", "accept"]]},
        {"votes": [["accept", "reject"]]},
    ],
)
def test_other_cases_excluded(change):
    assert not eligible(candidate() | change)
