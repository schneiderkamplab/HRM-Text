from scripts.dfm16_continue.finish import select


def test_independent_gates():
    p = {
        "family": "A",
        "messages": [
            {"content": "Et eventyr"},
            {"content": "En lille fugl sad i et stort gammelt træ og sang."},
        ],
    }
    seen = set()
    r = {"manual": "pass", "automated": "edited"}
    assert select(dict(r, manual="hold"), p, seen) == "hold"
    assert (
        select(dict(r, automated="review-disagreement"), p, seen)
        == "review-disagreement"
    )
    assert select(r, p, seen) == "selected"
    assert select(r, dict(p, family="B"), seen) == "duplicate"
    assert (
        select(
            r,
            dict(p, family="C", messages=[{"content": "En sang"}, p["messages"][1]]),
            seen,
        )
        == "duplicate"
    )
