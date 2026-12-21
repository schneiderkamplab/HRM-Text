import json

import pytest

from scripts.dfm16_v11.boundaries import classify
from scripts.dfm16_v11.review import requests
from scripts.dfm16_v11.screen import anchor, link


def example(values):
    calls = [
        {"id": str(i), "function": {"name": "weather", "arguments": {"city": v}}}
        for i, v in enumerate(values)
    ]
    return [
        {"role": "assistant", "tool_calls": calls},
        {
            "role": "tool",
            "tool_call_id": "0",
            "content": "\n".join(json.dumps({"city": v}) for v in values),
        },
    ]


def test_repeated_history_and_multi():
    ms = example(["Akureyri", "Reykjavík", "Aalborg"]) + example(["Berlin", "Madrid"])
    rebuilt, proof = link(ms, [], False)
    assert len(proof) == 2
    assert [r["tool_call_id"] for r in rebuilt if r["role"] == "tool"] == [
        "0",
        "1",
        "2",
        "0",
        "1",
    ]
    assert [r["content"] for r in rebuilt if r["role"] == "tool"] == ms[1][
        "content"
    ].splitlines() + ms[3]["content"].splitlines()


@pytest.mark.parametrize(
    "case", ["reverse", "cross", "dup", "missing", "wrong", "private"]
)
def test_fail_closed(case):
    ms = example(["London", "Berlin", "Madrid"])
    obs = ms[1]
    a, b, c = obs["content"].splitlines()
    if case == "wrong":
        obs["tool_call_id"] = "2"
    elif case == "private":
        ms[0]["content"] = "password"
    else:
        obs["content"] = "\n".join(
            {
                "reverse": [c, b, a],
                "cross": [a, b, json.dumps({"city": "Madrid", "extra": "Berlin"})],
                "dup": [a, b, b],
                "missing": [a, b],
            }[case]
        )
    with pytest.raises(ValueError):
        link(ms, [], False)


def test_legacy_and_distinct():
    tools = [{"function": {"name": "weather"}}]
    legacy = [
        {
            "role": "assistant",
            "function_calls": "weather(city='Berlin') | weather(city='Madrid')",
        },
        {"role": "environment", "content": example(["Berlin", "Madrid"])[1]["content"]},
    ]
    ms, proof = link(legacy, tools, True)
    assert anchor(*proof[0])
    assert [m["tool_call_id"] for m in ms[1:]] == ["local_0_0", "local_0_1"]


def test_counterfactuals():
    _ms, proof = link(example(["London", "Berlin", "Madrid"]), [], False)
    data = [[["x"], *proof[0]]]
    reviews = list(requests(data))
    assert reviews == list(requests(data))
    assert len(reviews) == 6
    for (_, _, kind, _), req in reviews:
        text = req["messages"][-1]["content"]
        assert text.count("assigned_result") == 3
        assert "London" in text and "Berlin" in text and "Madrid" in text
        if kind == "ambiguous":
            assert sorted(text.count(v) for v in ["London", "Berlin", "Madrid"]) == [
                1,
                2,
                3,
            ]


def test_literal_reasoning_tags():
    assert classify("line\n</think>\nresult") == "orphan_close"
    assert classify("<think>\nunfinished") == "orphan_open"
    assert classify("piece\n</think><turn|>\n") == "orphan_close"
    assert classify("description of </think> delimiters") == "inspect"
    assert classify("<think>\ntrace\n</think>\nanswer") == "balanced"


def test_repeated_result_never_clears_control(monkeypatch, tmp_path):
    from scripts.dfm16_v11 import review

    monkeypatch.setattr(review, "Q", tmp_path)
    _, proof = link(example(["London", "Berlin", "Madrid"]), [], False)
    data = [[["x"], *proof[0]]]
    lines = [
        key + ["accept" if key[2] == "direct" else "reject"]
        for key, req in requests(data)
    ]
    path = tmp_path / "votes.jsonl"

    def save():
        path.write_text("".join(json.dumps(r) + "\n" for r in lines))

    save()
    assert review.assess("votes", data) == {"x"}
    lines[-1][-1] = "invalid"
    save()
    assert not review.assess("votes", data)
    lines[-1][-1] = "accept"
    save()
    assert not review.assess("votes", data)
    lines[-1][-2] = "stale"
    save()
    with pytest.raises(ValueError):
        review.assess("votes", data)


def test_literal_positions_and_prompt_membership():
    import numpy as np

    from scripts.dfm16_v11.markup import detect, positions

    a = np.array([0, 36345, 1, 36345, 1], dtype=np.int32)
    marks = positions(a, 0)
    assert marks.tolist() == [1, 3]
    assert positions(a, 5).tolist() == [6, 8]
    keys = np.array([[0, 1, 2, 1], [0, 2, 4, 1], [2, 1, 3, 1]])
    assert detect(keys, marks, np.array([0], np.int32)).tolist() == [1, 2]
