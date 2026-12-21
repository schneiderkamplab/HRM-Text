import json

from scripts.dfm16_ten import (
    changes,
    finalists,
    format_fix,
    grow,
    ratings,
    translations,
)


def test_foreign_cues():
    row = {
        "side": "fo",
        "answer": "Det er ikke noget jeg kan gøre efter deres nye lov.",
        "prompt": "",
        "detected": "DANISH",
    }
    assert changes.evidence(row)
    assert not changes.evidence(dict(row, answer="Danmark København Oslo"))
    assert not changes.evidence(
        dict(
            row, answer=row["answer"] + " tað hevur við eisini fyri ikki verður hava tá"
        )
    )


def test_numerals():
    assert translations.years("1820 2022 12022 20222") == {"1820", "2022"}
    assert translations.numbers("22 22") != translations.numbers("22")


def test_format():
    p = grow.c.record(
        "da",
        "time",
        "f",
        "update",
        ['Brug JSON med nøglen "tid".', "19:00", "Og senere?", "21:00"],
        author="a",
        spec="x",
    )
    r = format_fix.fixed(p)
    assert [json.loads(m["content"]) for m in r["messages"][1::2]] == [
        {"tid": "19:00"},
        {"tid": "21:00"},
    ]
    p["messages"][0]["content"] += ' Og feltet "dato".'
    assert format_fix.fixed(p) is None


def test_holds_and_reuse(monkeypatch):
    s = "The old grey dog slept by the fire. Suddenly he heard a knock on the door. He stretched his legs and went to look. There stood his best friend with a big red ball. They played until sunset."
    p = {
        "id": "en-1",
        "language": "en",
        "seed": "x",
        "source": "s",
        "author": "m",
        "family": "abcd",
    }
    r = {
        "model": "m",
        "decision": s
        + "\n###\nThe red ball\n###\nWrite a short story about a dog and a ball.",
    }
    a = grow.parse(p, r)
    assert a and len(a["messages"]) == 4
    assert grow.parse(p, dict(r, model="other")) is None
    monkeypatch.setattr(ratings, "results", lambda: ({}, {}))
    assert list(finalists.choose([a, a])) == [a]
    monkeypatch.setattr(ratings, "results", lambda: ({}, {a["id"]: True}))
    assert not list(finalists.choose([a]))
