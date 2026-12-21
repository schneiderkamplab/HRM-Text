from fractions import Fraction

import pytest

from scripts.dfm16_growth.repair import answers
from scripts.dfm16_growth.review import followup, read


def test_edit_and_evidence():
    assert followup("edit", "A B A", "A|C") == "C B C"
    assert followup("quote", "A B A", "A B") == "A B"
    for task, value in [("edit", "D|X"), ("edit", "A|A"), ("quote", "B C")]:
        with pytest.raises(ValueError):
            followup(task, "A B A", value)


def test_dialogues():
    stories = list(read("stories.tsv"))
    assert len({r[0] for r in stories}) == 24
    for _, task, text, q, a in stories:
        assert q and followup(task, text, a)
    assert len(list(read("practical.tsv"))) == 8


def test_exact_repair_values():
    assert {k: v for k, (v, _) in answers().items()} == {
        210: 500,
        715: 71071,
        2649: 109630147,
        2651: 17179952705,
        2657: 3280467195,
        2677: 10544,
        2727: Fraction(-654, 5),
        2741: 32192,
        2787: 27096,
        2819: 3065086193031,
    }
