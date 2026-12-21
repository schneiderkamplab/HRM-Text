import pytest

from scripts.dfm16_v7.protocol import normalize
from scripts.dfm16_v8.recover import bind, target_text

TOOLS = [
    {
        "function": {
            "name": "f",
            "parameters": {"type": "object", "properties": {"s": {"type": "string"}}},
        }
    }
]


def fixture():
    return [
        {"role": "user", "content": "test"},
        {"role": "assistant", "function_calls": 'f(s="a | (b)")'},
        {"role": "environment", "content": '{"value":"ok"}'},
        {"role": "assistant", "content": "ok"},
    ]


def test_single_adjacency():
    source = fixture()
    messages = bind(source, TOOLS)
    normalized, _ = normalize({"messages": messages, "tools": TOOLS})
    assert normalized[1]["tool_calls"][0]["id"] == normalized[2]["tool_call_id"]
    assert normalized[2]["content"] == source[2]["content"]
    assert "tool_call_id" not in source[2]
    assert normalized[1]["tool_calls"][0]["function"]["arguments"] == {"s": "a | (b)"}


def test_parallel_prefix_only():
    m = fixture()
    m[1]["function_calls"] += ' | f(s="other")'
    m[2]["content"] = '{"value":1}\n{"value":2}'
    assert len(bind(m[:2], TOOLS)[1]["tool_calls"]) == 2
    with pytest.raises(ValueError, match="bundle"):
        bind(m, TOOLS)


@pytest.mark.parametrize("bad", ["{}", "invalid", '{"v":1,"v":2}', "[1,2]"])
def test_bad_result(bad):
    m = fixture()
    m[2]["content"] = bad
    with pytest.raises(ValueError):
        bind(m, TOOLS)


def test_conflicting_evidence():
    m = fixture()
    m[2]["tool_call_id"] = "unexpected"
    with pytest.raises(ValueError):
        bind(m, TOOLS)
    with pytest.raises(ValueError):
        bind(m[:2] + m[3:], TOOLS)


def test_reasoning_is_preserved():
    m = bind(fixture(), TOOLS)[1]
    direct = target_text(m)
    m["reasoning_content"] = "source reasoning"
    assert target_text(m) == "<|channel>thought\nsource reasoning\n<channel|>" + direct
