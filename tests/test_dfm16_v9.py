import pytest

from scripts.dfm16_v9.admit import classify
from scripts.dfm16_v9.decision import accepted
from scripts.dfm16_v9.judge import MODELS
from scripts.dfm16_v9.prepare import connect
from scripts.dfm16_v9.screen import assign
from scripts.dfm16_v9.semantic import requests


def example():
    return [{"name": "f", "arguments": {"city": city}} for city in ("Paris", "Madrid")]


def test_distinct_anchors():
    calls = example()
    y = [{"location": "Madrid"}, {"location": "Paris"}]
    assert assign(calls, y) == [1, 0]
    assert assign(calls, y[::-1]) == [0, 1]
    assert assign(calls, [{"t": 20}, {"t": 22}]) is None
    assert assign(calls, [y[0], y[0]]) is None
    assert assign(calls, [y[0], {"both": ["Paris", "Madrid"]}]) is None


def test_reverse_binding():
    m = [
        {"role": "user", "content": "Weather"},
        {"role": "assistant", "function_calls": 'f(city="Paris") | f(city="Madrid")'},
        {"role": "environment", "content": '{"where":"Madrid"}\n{"where":"Paris"}'},
        {"role": "assistant", "content": "Done"},
    ]
    t = [
        {
            "function": {
                "name": "f",
                "parameters": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                },
            }
        }
    ]
    y = [{"where": "Paris"}, {"where": "Madrid"}]
    out = connect(m, 1, t, example(), y, [1, 0])
    assert out[2]["tool_call_id"] == out[1]["tool_calls"][0]["id"]
    assert out[2]["content"] == '{"where":"Paris"}'
    with pytest.raises(ValueError):
        connect(m, 1, t, example(), y, [0, 1])


def test_dual_veto():
    d = {
        (m, k): "accept" if k == "direct" else "reject"
        for m in MODELS
        for k in ("direct", "swap", "ambiguous")
    }
    assert accepted(d, "direct")
    d[MODELS[0], "swap"] = "accept"
    assert not accepted(d, "direct")


def test_incomplete_or_stale_reviews():
    items = [[1, 2, 3, "ok", 4, 5, [], [], [], []]]
    journal = [key + ["accept"] for key, req in requests(items)]
    assert classify(items, journal[:1]) == ({(1, 2, 3): "incomplete"}, 1)
    assert classify(items, journal) == ({(1, 2, 3): "approved"}, 0)
    with pytest.raises(ValueError):
        classify(items, journal + journal)
    journal[0][3] = "stale"
    with pytest.raises(ValueError):
        classify(items, journal)


def test_resume_skips_completed_requests(tmp_path, monkeypatch):
    import asyncio
    import json

    from scripts.dfm16_v9 import judge

    items = [[1, 2, 3, "ok", 4, 5, [], [], [], []]]
    old = next(requests(items))[0] + ["accept"]
    path = tmp_path / "semantic.jsonl"
    path.write_text(json.dumps(old) + "\n")
    seen = []

    async def fake_post(self, req):
        seen.append(req["model"])
        return {
            "choices": [{"finish_reason": "stop", "message": {"content": "reject"}}]
        }

    monkeypatch.setattr(judge, "Q", tmp_path)
    monkeypatch.setattr(judge.Transport, "post", fake_post)
    asyncio.run(judge.run("semantic", items, requests))
    asyncio.run(judge.run("semantic", items, requests))
    assert seen == [MODELS[1]]
    assert classify(items, list(map(json.loads, path.open()))) == (
        {(1, 2, 3): "rejected"},
        0,
    )
