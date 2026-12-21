from collections import Counter

import pytest

from scripts.dfm16_jury import repairs, report, rules
from scripts.dfm16_jury.view import show


def dialogue():
    return {
        "language": "da",
        "task": "cut",
        "messages": [
            {"content": s}
            for s in (
                "Skriv om regn.",
                "Himlen lyste i alle regbuens farver. Det regnede.",
                "Fjern sætningen, der starter med »Det regnede«.",
                "Himlen lyste i alle regbuens farver.",
            )
        ],
    }


def test_followup():
    p = dialogue()
    assert rules.flags(p) == ["diction"]
    assert "[-{Det regnede}.-]" in show([m["content"] for m in p["messages"]])
    edited = repairs.apply(p, [("regbuens", "regnbuens")])
    assert "regnbuens" in edited[-1]["content"]
    assert "regbuens" in p["messages"][-1]["content"]
    assert not rules.flags(dict(p, messages=edited))
    edited[-1]["content"] += "!"
    assert "follow" in rules.flags(dict(p, messages=edited))


def test_hint_ambiguity():
    p = dialogue()
    p["messages"][1]["content"] += " Det regnede."
    assert "hint" in rules.flags(p)


def test_open_ending():
    p = dialogue()
    p.update(task="title", language="en")
    p["messages"][0]["content"] = "What happens next?"
    p["messages"][1]["content"] = "Who was there?"
    assert rules.flags(p) == []
    p["messages"][0]["content"] = "Finish the tale."
    assert rules.flags(p) == ["possible-cliffhanger"]


def test_decisions():
    assert report.priority([], None) == "missing-vote"
    assert report.priority(["comma"], "accept") == "inspect-rules"
    assert report.priority([], "reject") == "inspect-editor"
    assert report.priority([], "accept") == "review-first"
    with pytest.raises(ValueError):
        report.priority([], "invalid")


def test_labels():
    labs = rules.labels()
    assert len(labs) == 1000
    assert Counter(v["label"] for v in labs.values()) == {
        "clean": 501,
        "edit": 425,
        "hold": 74,
    }
    assert max(repairs.PATCH) <= 600
    assert all(labs[i]["label"] != "clean" for i in repairs.PATCH)


def test_deck(tmp_path, monkeypatch):
    from scripts.dfm16_jury import deck

    monkeypatch.setattr(deck, "OUT", tmp_path)
    rows = [
        {
            "family": str(i),
            "line": i,
            "id": i,
            "language": "da" if i % 2 else "en",
            "route": route,
        }
        for i, route in enumerate(
            (
                "review-first",
                "inspect-editor",
                "sample-dev",
                "sample-test",
                "prior-hold",
                "inspect-rules",
                "missing-vote",
                "review-first",
            ),
            1,
        )
    ]
    source = [{**r, **dialogue()} for r in rows]
    deck.build(rows, source, {7})
    key = deck.read(tmp_path / "next-key.jsonl")
    assert key[0]["id"] == 1
    assert {p["id"] for p in key} == {1, 2, 6, 8}
    assert all(
        len(messages) == 4 for messages in deck.read(tmp_path / "next-blind.jsonl")
    )
