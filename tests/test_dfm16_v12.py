import pytest

from scripts.dfm16_v12.bind import judge, variants
from scripts.dfm16_v12.controls import controls
from scripts.dfm16_v12.resolve import decide, unsupported


def test_weather():
    _, ms, _ = next(controls())
    orig, swap = list(variants(ms))
    assert swap[1][2]["content"] == ms[3]["content"]
    assert swap[1][2]["tool_call_id"] == "0"
    assert orig[1] == ms and swap[1][-1] == ms[-1]
    assert not unsupported(ms)
    assert unsupported(list(controls())[3][1])
    ms[3]["content"] = ms[2]["content"]
    assert len(list(variants(ms))) == 1
    ms[3]["tool_call_id"] = "0"
    with pytest.raises(ValueError):
        list(variants(ms))


def test_product():
    _, ms, _ = next(controls())
    assert len(list(variants(ms * 2))) == 4
    with pytest.raises(ValueError):
        list(variants(ms * 3))


def test_consensus():
    d = {(i, m): "reject" for i in range(2) for m in judge.MODELS}
    assert decide(d, 2) == ("none", [])
    for m in judge.MODELS:
        d[1, m] = "accept"
    assert decide(d, 2) == ("reassigned", [1])
    d[0, judge.MODELS[0]] = "accept"
    assert decide(d, 2) == ("disputed", [])
    d[0, judge.MODELS[1]] = "accept"
    assert decide(d, 2) == ("multiple", [0, 1])
    d.popitem()
    assert decide(d, 2) == ("pending", [])


def test_numeric_evidence():
    from scripts.dfm16_v12.numeric import classify

    def verdict(tool, answer, icelandic=False):
        return classify(
            [
                {"role": "tool", "content": tool},
                {"role": "assistant", "content": answer},
            ],
            icelandic,
        )[0]

    assert verdict("0.36 790.8477", "1. 36%\n2. $790.85") == "supported"
    assert verdict("12 5", "12 - 5 = 7") == "supported"
    assert verdict("12 5 9", "12 - 5 = 9") == "wrong_equation"
    assert verdict("12 5", "9°C") == "unverified"
    assert verdict("1250.25", "1.250,25", True) == "supported"
    assert verdict("1250.25", "1.250,26", True) == "unverified"
    assert verdict("0.36", "38%") == "unverified"
    assert verdict("1.2345", "1.23%") == "unverified"


def test_binary_addition():
    from scripts.dfm16_v12.numeric import classify

    for name in (
        "math.binary_addition",
        "binary_addition",
        "module_name.binary_addition",
    ):
        ms = [
            {"role": "user", "content": "Add 1011 and 1100 in binary."},
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": name,
                            "arguments": {"a": "1011", "b": "1100"},
                        }
                    }
                ],
            },
            {"role": "tool", "content": "10111"},
            {"role": "assistant", "content": "1011 + 1100 = 10111"},
        ]
        assert classify(ms)[0] == "supported"
        ms[-1]["content"] = "1011 + 1100 = 10110"
        assert classify(ms)[0] == "wrong_equation"
