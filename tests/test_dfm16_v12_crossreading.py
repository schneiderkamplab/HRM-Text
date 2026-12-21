import json

import pytest

from scripts.dfm16_v12.story_crossreading import parse, reused_name


def test_exact_evidence_and_wrapper():
    p = {"source": "The train left at noon.", "task": "qa"}
    obj = {
        "user": "Hvornår kørte toget?",
        "answer": "Ved middagstid.",
        "evidence": p["source"],
    }
    text = json.dumps(obj)
    assert parse(p, text) == parse(p, "```json\n" + text + "\n```")
    for raw in [
        text + " extra",
        json.dumps(obj | {"evidence": "The train left at dawn."}),
        json.dumps(obj | {"user": "?" + p["source"] + "?"}),
        "[]",
    ]:
        with pytest.raises(ValueError):
            parse(p, raw)


def test_cast_at_sentence_start():
    assert reused_name("Samuel sat on a fence.")
    assert not reused_name("The kite was red.")
