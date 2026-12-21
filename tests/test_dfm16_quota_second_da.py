from scripts.dfm16_quota import second_da


def test_second_da_requires_isolated_missing_verdict():
    row = {
        "lang": "da",
        "manual": "pass",
        "action": "review-disagreement",
        "votes": [[None, "accept"], ["accept", "accept"]],
    }
    assert second_da.eligible(row)
    for changes in (
        {"manual": "edit"},
        {"lang": "en"},
        {"action": "selected"},
        {"votes": [["reject", "accept"], ["accept", "accept"]]},
        {"votes": [[None, "accept"], ["accept", "reject"]]},
        {"votes": [[None, "accept"], ["accept", None]]},
    ):
        assert not second_da.eligible({**row, **changes})


def test_second_da_preserves_criteria_and_logic():
    standard = list(second_da.s.jobs(second_da.ROOT, [], "da"))
    changed = list(second_da.jobs([]))
    assert len(standard) == len(changed) == 2
    assert standard[1] == changed[1]
    assert standard[0][:2] == changed[0][:2]
    criteria, ending = standard[0][2].rsplit("Svar kun", 1)
    assert ending == " accept eller reject."
    assert changed[0][2].startswith(criteria)
    assert changed[0][2].endswith("No punctuation or explanation.")
