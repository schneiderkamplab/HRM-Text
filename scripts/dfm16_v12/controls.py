"""Known-answer comparisons, including reversed inputs and invariant questions."""

import asyncio
import json

from scripts.dfm16_v12.bind import Q, judge, requests, rows


def controls():
    tools = [
        {
            "type": "function",
            "function": {
                "name": "weather",
                "description": "Return the temperature in Celsius.",
                "parameters": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                },
            },
        }
    ]
    for n, (a, b) in enumerate(
        [
            ("Copenhagen", "Helsinki"),
            ("Paris", "Madrid"),
            ("Rome", "Oslo"),
            ("Berlin", "Vienna"),
        ]
    ):
        x, y = 12 + n, 5 + n
        for kind, (q, answer) in enumerate(
            [
                (
                    "Which city is warmer?",
                    f"{a} is warmer at {x}°C compared with {y}°C in {b}.",
                ),
                (
                    "Which city is warmer?",
                    f"{b} is warmer at {x}°C compared with {y}°C in {a}.",
                ),
                ("How many degrees apart are they?", "The difference is 7°C."),
                ("How many degrees apart are they?", "The difference is 9°C."),
            ]
        ):
            ms = [
                {
                    "role": "user",
                    "content": f"Check the current temperatures in {a} and {b}. " + q,
                },
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": str(i),
                            "type": "function",
                            "function": {
                                "name": "weather",
                                "arguments": {"city": city},
                            },
                        }
                        for i, city in enumerate((a, b))
                    ],
                },
                *[
                    {
                        "role": "tool",
                        "tool_call_id": str(i),
                        "content": json.dumps({"temperature": temp}),
                    }
                    for i, temp in enumerate((x, y))
                ],
                {"role": "assistant", "content": answer},
            ]
            yield [0, n, kind], ms, tools


if __name__ == "__main__":
    judge.Q = Q
    asyncio.run(judge.run("order-controls", list(controls()), requests))
    expected = {
        (tuple(s), m, i, h): "accept" if s[2] in (i, 2) else "reject"
        for (s, m, i, h), req in requests(controls())
    }
    errors = []
    for s, m, i, h, v in rows(Q / "order-controls.jsonl"):
        if expected.pop((tuple(s), m, i, h)) != v:
            errors.append([s, m, i, v])
    if expected:
        raise ValueError("coverage")
    print(errors)
