import json
from fractions import Fraction

import numpy as np
import pytest

from scripts.dfm16_scale import backing, gaps, math_fix, project, proof, screen, select


def test_repetition_and_corruption():
    a = np.r_[np.arange(12), 238479, np.tile(np.arange(8), 16)].astype("i4")
    assert backing.flags(a, 100, 14).tolist() == [[112, 1], [113, 2]]
    assert backing.flags(a[:10], 0, 10).shape == (0, 2)
    assert project.match(
        np.array([1, 4, 8]), np.array([3, 5, 3]), np.array([4, 7]), 2
    ).tolist() == [1]


def test_short_and_natural_followups():
    p = {
        "id": "en-00000",
        "language": "en",
        "author": "a",
        "family": "test",
        "source": {},
        "form": "letter",
        "task": "quote",
    }
    text = "My coat got stuck in the door and the bus took off without me. Someone must have spotted my empty sleeves waving goodbye because the driver stopped at the next corner."
    r = {
        "model": "a",
        "decision": "Give me a little story about a lost coat.\n###\n"
        + text
        + "\n###\nQuote the first line.\n###\n"
        + text.split(".")[0]
        + ".",
    }
    a = screen.parse(p, r)
    assert a and screen.key(a, "meaning") != screen.key(a, "language")
    assert not screen.parse(p, {**r, "decision": r["decision"] + " Another sentence."})
    assert not screen.parse(p, {**r, "model": "bad"})
    keep, held = select.choose([a, {**a, "id": "b", "family": "other"}], [], [])
    assert len(keep) == len(held) == 1
    assert select.choose([], [{**a, "messages": a["messages"][:2]}], []) == ([], {})


def test_journal_integrity(tmp_path):
    p = tmp_path / "history"
    r = {
        "model": "test",
        "expected": None,
        "id": "a",
        "attempt": 1,
        "decision": "reject",
    }
    p.write_text(json.dumps(r) + "\n")
    assert proof.history(p, "test", {"a"})["a"] == r
    p.write_text(
        json.dumps(r) + "\n" + json.dumps({**r, "attempt": 2, "decision": "accept"})
    )
    with pytest.raises(ValueError):
        proof.history(p, "test", {"a"})


def test_date_update_and_unknown_counts():
    assert gaps.calendar("2028-03-01", -1) == "2028-02-29"
    assert gaps.calendar("2026-12-22", 14) == "2027-01-05"
    assert json.loads(gaps.record("a,b", "0,?")) == {"a": 0, "b": None}
    assert len(gaps.build()) == 36
    with pytest.raises(ValueError):
        gaps.record("a,a", "1,2")


def test_arithmetic_edits():
    a = math_fix.answers()
    assert a[12][0] == 398 and (907223 + 398) % 577 == 0
    assert a[5][0] == 963
    assert a[24][0] == 3137
    assert a[37][0] == 282 and 2 * 3 * 277 * 569 == 945678
    assert a[39][0] == round(Fraction(127, 100) ** 5 * 150)
    assert a[73][0] == 654729075


def test_runaway_policy():
    from scripts.dfm16_scale.runaway import severe

    assert severe(600, 1200, 2, "What is the sum?")
    assert not severe(600, 1200, 2, "Repeat this string")
    assert not severe(150, 300, 0, "Write a song")
    assert not severe(600, 1600, 0, "Brief answer")
    assert not severe(600, 1200, 24, "Give a table")


def test_prompt_reuse():
    from scripts.dfm16_scale.select import choose

    q = "Could you tell a little story about a bear under the kitchen sink"
    a = "The little boy saw the bear. He had never seen such a funny animal in his kitchen before. It was cooking an egg."
    b = "What a terrible mess it was. I asked how on earth the eggs had ended up inside the pocket of my winter jacket."

    def make(i, s):
        return screen.c.record(
            "en",
            "story",
            str(i),
            "why",
            [q + " " + str(i), s, "Why is that?", "Because of the egg."],
            form="story",
            seed_id=f"en-{i}",
        )

    selected, held = choose([make(1, a), make(2, b)], [], [])
    assert len(selected) == 1 and list(held.values()) == ["near-request"]
