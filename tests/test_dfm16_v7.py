import json

import jinja2
import numpy as np
import pytest
from tokenizers import Tokenizer

from scripts.dfm16_v7.build import lookup, make
from scripts.dfm16_v7.census import BASE
from scripts.dfm16_v7.protocol import (
    encode,
    expected,
    native,
    normalize,
    parse_calls,
    typed,
)


def test_strings():
    name = "stock/earnings-history/{stock}"
    assert parse_calls(
        name + '(s="a | (b)", n=[false, null, {"x":-4}]) | f()', [name, "f"]
    ) == [(name, {"s": "a | (b)", "n": [False, None, {"x": -4}]}), ("f", {})]
    assert typed('{"a":"b\\"c"}') == {"a": 'b"c'}
    with pytest.raises(ValueError):
        native(None)


@pytest.mark.parametrize(
    "bad",
    [
        "a=run()",
        "4",
        "1,2",
        "x=1,x=2",
        '{"x":1,"x":2}',
        '{"n":NaN}',
        "**kw",
        "a=thing.attr",
    ],
)
def test_invalid(bad):
    with pytest.raises((ValueError, SyntaxError)):
        typed(bad)


def example():
    tool = {
        "type": "function",
        "function": {
            "name": "f",
            "description": "Lookup",
            "parameters": {
                "type": "object",
                "properties": {"x": {"type": "integer"}},
                "required": ["x"],
            },
        },
    }

    def call(k, x):
        return {
            "type": "function",
            "id": k,
            "function": {"name": "f", "arguments": {"x": x}},
        }

    return {
        "tools": [tool],
        "messages": [
            {"role": "user", "content": "Look up"},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [call("a", 1), call("b", 2)],
            },
            {"role": "tool", "tool_call_id": "a", "content": "first"},
            {"role": "tool", "tool_call_id": "b", "content": "second"},
            {"role": "assistant", "content": "", "tool_calls": [call("c", 3)]},
            {"role": "tool", "tool_call_id": "c", "content": "third"},
            {"role": "assistant", "content": "Done"},
        ],
    }


def test_associations():
    for k in ("b", "q", None):
        r = example()
        r["messages"][2]["tool_call_id"] = k
        with pytest.raises(ValueError):
            normalize(r)
    r = example()
    r["messages"][1]["role"] = "user"
    with pytest.raises(ValueError):
        normalize(r)
    r = example()
    r["tools"][0]["function"]["parameters"]["$ref"] = "file:///bad"
    with pytest.raises(ValueError):
        normalize(r)
    r = example()
    r["messages"] = r["messages"][:3]
    with pytest.raises(ValueError):
        normalize(r)
    r["messages"].pop()
    assert len(normalize(r)[0][-1]["tool_calls"]) == 2


@pytest.mark.skipif(not BASE.exists(), reason="requires frozen v6")
def test_gemma():
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    ms, tools = normalize(example())
    for j in (1, 4, 6):
        x, y = encode(ms, tools, j, tok, template)
        assert x.count(51) == {1: 0, 4: 2, 6: 3}[j]
        assert 51 not in y
        assert tok.decode(y, skip_special_tokens=False) == (
            expected(ms[j]["tool_calls"]) if j < 6 else "Done<turn|>\n"
        )


def test_exact_join_repeats():
    a = np.array([[1, 2, 3, 4], [1, 2, 3, 5], [1, 2, 3, 4], [1, 2, 3, 6]])
    ix, k = lookup(make(a[:2]), a[:2], *a.T)
    assert ix.tolist() == [0, 1, 2] and k.tolist() == [0, 1, 0]


def test_schema_repairs_are_narrow():
    from jsonschema.exceptions import SchemaError

    from scripts.dfm16_v7.schema_patch import repair

    declared = {
        "type": "object",
        "required": ["q"],
        "properties": {
            "q": {"type": "string", "required": True, "description": ["a", "b"]}
        },
    }
    repair(declared)
    assert declared["properties"]["q"] == {
        "type": "string",
        "description": "['a', 'b']",
    }
    assert declared["required"] == ["q"]
    with pytest.raises(SchemaError):
        repair({"properties": {"q": {"required": True}}})


def test_missing_result_and_duplicate_ids():
    r = example()
    del r["messages"][3]
    with pytest.raises(ValueError, match="missing_result"):
        normalize(r)
    r = example()
    r["messages"][1]["tool_calls"][1]["id"] = "a"
    with pytest.raises(ValueError, match="duplicate_call_id"):
        normalize(r)
