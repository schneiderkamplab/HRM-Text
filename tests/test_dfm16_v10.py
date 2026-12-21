import json

import pytest

from scripts.dfm16_v10.icelandic import inspect
from scripts.dfm16_v10.prepare import split
from scripts.dfm16_v10.toolmind import digest


def example():
    cities = ["Akureyri", "Reykjavík"]
    return {
        "target_message_index": 3,
        "messages": [
            {"role": "user", "content": "Veðrið?"},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "type": "function",
                        "id": str(i),
                        "function": {"name": "weather", "arguments": {"city": c}},
                    }
                    for i, c in enumerate(cities)
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "0",
                "content": "\n".join(json.dumps({"city": c}) for c in cities),
            },
            {"role": "assistant", "content": "Svar"},
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "weather",
                    "parameters": {
                        "type": "object",
                        "properties": {"city": {"type": "string"}},
                    },
                },
            }
        ],
    }


def test_split_preserves_text():
    r = example()
    reason, pair = inspect(r, 3)
    assert reason == "candidate"
    ms = split(r, 3, pair)
    assert [m["tool_call_id"] for m in ms[2:4]] == ["0", "1"]
    assert [m["content"] for m in ms[2:4]] == r["messages"][2]["content"].splitlines()
    assert ms[4]["content"] == "Svar"


@pytest.mark.parametrize(
    "case", ["swap", "duplicate", "missing", "wrong_id", "shared", "private"]
)
def test_deny_ambiguous(case):
    r = example()
    obs = r["messages"][2]
    a, b = obs["content"].splitlines()
    if case == "wrong_id":
        obs["tool_call_id"] = "1"
    elif case == "private":
        r["messages"][0]["content"] = "a@b"
    elif case == "shared":
        r["messages"][1]["tool_calls"][1]["function"]["arguments"]["city"] = "Akureyri"
    else:
        obs["content"] = {
            "swap": b + "\n" + a,
            "duplicate": a + "\n" + a,
            "missing": a,
        }[case]
    assert inspect(r, 3)[1] is None
    with pytest.raises(ValueError):
        split(r, 3, None)


def test_schema_and_prior_gap():
    r = example()
    pair = inspect(r, 3)[1]
    r["tools"][0]["function"]["parameters"]["properties"] = {}
    with pytest.raises(ValueError, match="schema_mismatch"):
        split(r, 3, pair)
    r = example()
    r["messages"].insert(1, r["messages"][1])
    r["target_message_index"] = 4
    with pytest.raises(ValueError, match="missing_result"):
        split(r, 4, pair)


def test_mask_digest():
    assert digest([1], [2, 3]) != digest([1, 2], [3])


def test_both_judges_required():
    from scripts.dfm16_v10.finish import MODELS, outcomes

    votes = [
        [[n], model, "full", "hash", v]
        for n, choices in enumerate(
            [
                ("accept", "accept"),
                ("reject", "reject"),
                ("accept", "reject"),
                ("invalid", "accept"),
            ]
        )
        for model, v in zip(MODELS, choices, strict=True)
    ]
    assert outcomes(votes) == {"approved": 1, "rejected": 1, "split": 1, "invalid": 1}
    with pytest.raises(ValueError):
        outcomes(votes[:-1])
    with pytest.raises(ValueError):
        outcomes(votes + [votes[0]])
