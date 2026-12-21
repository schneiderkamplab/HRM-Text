from collections import Counter

import pytest

from scripts.dfm16_v12.tool_arithmetic import CONTRACTS, expected, inspect


@pytest.mark.parametrize(
    ("name", "args", "want"),
    [
        ("calculate_angle", {"hour": 3, "minute": 30}, 75),
        ("calculate_angle", {"hour": 15, "minute": 15}, 7.5),
        ("calculate_grade", {"scores": [85, 90, 78], "weights": [0.3, 0.5, 0.2]}, 86.1),
        ("displacement", {"initial_velocity": 10, "acceleration": 2, "time": 5}, 75),
        ("count_bits", {"num": 5000}, 5),
        ("least_common_multiple", {"a": 84, "b": 96}, 672),
        ("is_power", {"num": 512, "base": 4}, False),
        (
            "compound_interest",
            {"principal": 1500, "rate": 0.03, "time": 5, "n": 2},
            1740.81123754,
        ),
    ],
)
def test_examples(name, args, want):
    assert expected(name, args)[0] == pytest.approx(want)


def test_contract_and_binding():
    name = "clock.calculate_angle"
    tools = [{"function": {"name": name, "description": CONTRACTS["calculate_angle"]}}]
    call = {
        "id": "a",
        "function": {"name": name, "arguments": {"hour": 3, "minute": 30}},
    }
    ms = [
        {"role": "assistant", "tool_calls": [call]},
        {"role": "tool", "tool_call_id": "a", "content": '{"result":165}'},
    ]
    c = Counter()
    assert len(list(inspect(ms, tools, c))) == 1
    assert not list(inspect(ms, [], c))
    ms[1]["content"] = '{"angle":75}'
    assert not list(inspect(ms, tools, c))
    assert c["calculate_angle"] == 2
    ms[1]["tool_call_id"] = "other"
    with pytest.raises(ValueError):
        list(inspect(ms, tools, c))
