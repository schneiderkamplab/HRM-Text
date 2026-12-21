import json

import pytest

from scripts.dfm16_v12.story_workbench import assemble
from scripts.dfm16_v12.story_workbench_check import draw

BASE = {
    "task": "revision",
    "changes": 2,
    "writer": "hidden",
    "language": "en",
    "id": "secret",
}
REQUEST = "Can you tell me a tale about a clock?"
ANSWER = "The hands spun. It struck noon."
EDITS = [
    {
        "user": "Give the clock a fault.",
        "old": "The hands spun.",
        "new": "The hour hand fell off.",
    },
    {
        "user": "Where did it land?",
        "old": "The hour hand fell off.",
        "new": "The hour hand fell into the soup.",
    },
]


def test_replay_and_blinding():
    p = assemble(BASE, REQUEST, ANSWER, json.dumps({"edits": EDITS}))
    assert (
        p["messages"][-1]["content"]
        == "The hour hand fell into the soup. It struck noon."
    )
    view = draw([p])[0]
    assert set(view) == {"hash", "messages", "task", "language"}
    with pytest.raises(ValueError):
        draw([p, p])


@pytest.mark.parametrize(
    "second",
    [
        {"old": "It struck noon."},
        {"new": "The hands spun."},
        {"new": "It struck noon."},
        {"user": "Say The hour hand fell into the soup."},
    ],
)
def test_bad_chain(second):
    with pytest.raises(ValueError):
        assemble(
            BASE, REQUEST, ANSWER, json.dumps({"edits": [EDITS[0], EDITS[1] | second]})
        )
