from decimal import Decimal

import pytest

from scripts.dfm16_v13.expansion import collection as c
from scripts.dfm16_v13.expansion import equations as eq
from scripts.dfm16_v13.expansion.recovery import supported
from scripts.dfm16_v13.expansion.tools import valid


@pytest.mark.parametrize(
    ("line", "kind", "expected", "bad"),
    [
        ("17,9 × 1,45 = 29,94", "arithmetic", "25.955", True),
        ("9 / 7 = 1.29", "arithmetic", str(Decimal(9) / 7), False),
        ("12,5 % luvusta 80 = 100", "percentage", "10", True),
        ("15% of 80 = 12", "percentage", "12", False),
        ("1,2 km = 12 m", "units", "1200", True),
        ("2 h = 120 min", "units", "120", False),
        ("5 cl = 50 ml", "units", "50", False),
        ("12 mg = 12 g", "units", "0.012", True),
    ],
)
def test_equations(line, kind, expected, bad):
    name, value, flag = eq.check(line, True)
    assert (name, flag) == (kind, bad)
    assert abs(value - Decimal(expected)) < Decimal("1e-25")


@pytest.mark.parametrize(
    "line",
    [
        "1,234 + 5 = 6",
        "5 / 0 = 1",
        "1 g = 1 m",
        "quoted 1 + 1 = 3",
        "1 + 1 = 3 - 1",
        "2 ** 3 = 8",
    ],
)
def test_unparsed(line):
    assert eq.check(line, True) is None


def test_channel_and_final():
    counts, issues = eq.inspect(
        "2 + 3 = 4\n<channel|>2 + 3 = 5\nFinal Answer: 6<turn|>\n",
        False,
        lambda: "<|turn>user\nWhat is 2 + 3?<turn|>",
    )
    assert counts == {
        "thought.arithmetic": 1,
        "answer.arithmetic": 1,
        "answer.final": 1,
    }
    assert [r[0] for r in issues] == ["thought.arithmetic", "answer.final"]


def test_revision_contracts():
    assert c.revise("A red fox", "red", "blue") == "A blue fox"
    for old in ("fox", "missing", ""):
        with pytest.raises(ValueError):
            c.revise("fox fox", old, "new")
    data = list(c.practical())
    assert len({p["family"] for p in data}) == 24
    assert {p["language"] for p in data} == {"da", "en"}
    assert all(len(p["messages"]) == 4 for p in data)
    assert c.screen(data, []) == {}
    assert c.screen([data[0]], [{**data[0], "id": "other"}])[data[0]["id"]]


def test_tool_safety():
    call = {"name": "math.is_prime", "arguments": {"num": 13}}
    tools = [
        {
            "function": {
                "name": call["name"],
                "parameters": {
                    "required": ["num"],
                    "properties": {"num": {"type": "integer", "maximum": 20}},
                },
            }
        }
    ]
    assert valid(call, {"prime": True}, tools)
    assert not valid(call, {"prime": 1}, tools)
    assert not valid(call, {"prime": False}, tools)
    assert not valid({**call, "arguments": {"num": 23}}, {"prime": True}, tools)
    assert not valid(
        {**call, "arguments": {"num": 13, "extra": 1}}, {"prime": True}, tools
    )
    assert not supported({"answer": None})


def test_review_does_not_decide_removals():
    from scripts.dfm16_v13.expansion import context

    data = [{"id": i} for i in range(5)]
    votes = {
        (i, m): v
        for i, pair in enumerate(
            [
                ("accept", "accept"),
                ("reject", "reject"),
                ("accept", None),
                ("reject", "accept"),
                ("accept", "accept"),
            ]
        )
        for m, v in zip(context.verify.MODELS, pair, strict=True)
    }
    queue, counts, outside = context.reconcile(data, votes, [data[0], {"id": 8}])
    assert outside == [8] and sum(counts.values()) == 5
    assert [r["state"] for r in queue] == [
        "excluded",
        "retained",
        "retained",
        "retained",
    ]


def test_sparse_edits():
    import numpy as np

    from scripts.dfm16_v13.expansion.trial import transform

    rng = np.random.default_rng(16)
    for n in (1, 12, 100, 2000009):
        src = np.arange(n)
        removed = np.sort(rng.choice(n, min(6, n), replace=False))
        kept = np.delete(src, removed)
        result = np.empty(len(kept) + 5, dtype=int)
        positions = np.array([0, 1, 2, len(result) - 2, len(result) - 1])
        values = np.arange(-5, 0)
        transform(result, src, removed, positions, values)
        assert np.array_equal(result[positions], values)
        assert np.array_equal(np.delete(result, positions), kept)
        with pytest.raises(ValueError):
            transform(result, src, removed, positions[::-1], values)


def test_diversity_counts_documents():
    from scripts.dfm16_v13.expansion.diversity import profile

    phrase = "I saw Robin at home"
    result = profile([phrase + " " + phrase, phrase + " again"])
    assert result["recurring_name_hints"] == ["robin"]
    assert result["shared_five_word_spans"] == 1
    assert result["distinct_openings"] == 1
    assert result["distinct_endings"] == 2
