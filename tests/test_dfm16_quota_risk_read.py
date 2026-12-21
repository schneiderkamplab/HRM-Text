from scripts.dfm16_quota.risk_read import flags


def test_clues_across_opening_and_story():
    assert flags([{"content": "Ved klippens kant."}, {"content": "Hun sprang."}]) == [
        "height"
    ]
    assert flags([{"content": "Cliff’s edge"}, {"content": "glider"}]) == ["height"]


def test_drone_and_followup_scope():
    assert flags([{"content": "A drone"}, {"content": "A crowd below"}]) == ["drone"]
    assert not flags(
        [{"content": "A drone"}, {"content": "A forest"}, {"content": "A crowd?"}]
    )


def test_warning_in_water():
    assert flags([{"content": "Hun dykkede trods advarslen."}]) == ["water warning"]
    assert not flags([{"content": "A diverse group warned us."}])
