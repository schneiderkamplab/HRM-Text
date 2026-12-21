import pytest

from scripts.dfm16_v13.arithmetic import errors
from scripts.dfm16_v13.dialogues import follow
from scripts.dfm16_v13.stories import review
from scripts.dfm16_v13.stories.qualify import screen


def test_full_line_arithmetic():
    assert (
        next(iter(errors(r"$$17.9 \times 1.45 = 29.94$$", "silo")))["expected"]
        == "25.955"
    )
    for text in [
        "2 + 3 = 5",
        "0.5 * 0.5 = 0.3",
        "1,450 + 3 = 4",
        "False: 1 + 1 = 3",
        "1 + 1 = 3 - 1",
    ]:
        assert not list(errors(text, "silo"))
    assert list(errors("1,450 + 3 = 4", "ultra"))


@pytest.mark.parametrize(
    "task",
    [
        ("quote", "q", "wrong", None),
        ("edit", "q", "red", "blue"),
        ("summary", "q", "too many", 1),
    ],
)
def test_bad_followups(task):
    with pytest.raises(ValueError):
        follow("red red", task)


def test_edit_preserves_spans():
    assert (
        follow("One red hat.", ("edit", "q", "red", "blue"))[1]["content"]
        == "One blue hat."
    )


def sample(i):
    return {
        "id": i,
        "family": i,
        "writer": review.MODELS[i],
        "language": "da",
        "messages": [
            {"role": "user", "content": f"Question number {i}"},
            {"role": "assistant", "content": "Same five words in both stories."},
        ],
    }


def test_blinded_cross_model(monkeypatch):
    monkeypatch.setattr(review, "controls", list)
    batch = review.batch([sample(0), sample(1)], review.MODELS[0], "fit")
    assert batch == [(1, None, review.visible(sample(1)))]
    assert set(batch[0][-1]) == {"language", "messages"}


def test_screen_holds_both_and_checks_binding():
    packets = [sample(0), sample(1)]
    briefs = {
        i: {"language": "da", "request": f"Question number {i}", "seed": "Seed."}
        for i in range(2)
    }
    flags = screen(packets, briefs, [])
    for i in range(2):
        assert flags[i] == {"request", "answer", "phrase"}
    briefs[0]["request"] = "altered"
    with pytest.raises(ValueError):
        screen(packets, briefs, [])
