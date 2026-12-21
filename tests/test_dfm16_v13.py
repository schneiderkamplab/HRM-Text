import pytest

from scripts.dfm16_v13 import assessment, editorial, paired, verify
from scripts.dfm16_v13.analysis import contrast, diversity

MODEL, OTHER = paired.MODELS


def sample():
    p = {
        "id": "p",
        "writer": MODEL,
        "language": "en",
        "family": "f",
        "form": "letter",
        "request": "Tell me about a fish",
        "examples": ["a", "b", "c"],
        "seed": "An old fish",
    }
    answers = {
        ("p-" + a, MODEL): "The fish moonlights at a bakery " + a for a in paired.ARMS
    }
    return p, answers, paired.assemble([p], answers)


def test_matching():
    p, answers, packets = sample()
    refs = [
        {"id": k, "messages": [{}, {"content": "Example " + k}]} for k in p["examples"]
    ]
    inputs = {k: q for k, _, q in paired.write_items([p], refs, MODEL)}
    assert "Example a" not in inputs["p-direct"]
    assert inputs["p-examples"].count("Example ") == 3
    assert all(text.endswith(p["request"]) for text in inputs.values())
    assert assessment.items(packets, MODEL, "coherence") == []
    judged = assessment.items(packets, OTHER, "coherence")
    assert len(judged) == 2
    assert all(
        set(v) == {"messages", "language"}
        and v["messages"][0]["content"] == p["request"]
        for _, _, v in judged
    )
    answers["p-direct", MODEL] = None
    with pytest.raises(ValueError):
        paired.assemble([p], answers)


def test_blind():
    _, _, data = sample()
    visible, key = assessment.blind(data)
    lines = ["0\t101\tplot", "1\t111\tclear"]
    assert len(editorial.reconcile(data, visible, key, lines)) == 2
    with pytest.raises(ValueError):
        editorial.reconcile(data, visible, key[::-1], lines)
    with pytest.raises(ValueError):
        editorial.reconcile(data, visible, key, lines[:1])
    data[0]["messages"][0]["content"] = "changed"
    with pytest.raises(ValueError):
        assessment.blind(data)


def test_overlap():
    p, _, data = sample()
    p["examples"] = []
    _, flags = diversity(data, [], {"f": p})
    assert "phrase" in flags["p-direct"]
    for row in data:
        row["messages"][0]["content"] = "The fish moonlights at a bakery"
    _, flags = diversity(data, [], {"f": p})
    assert "phrase" not in flags["p-direct"]


def test_difference():
    assert (
        contrast(
            [{"direct": False, "examples": True}, {"direct": True, "examples": True}]
        )["difference_pp"]
        == 50
    )
    with pytest.raises(ValueError):
        contrast([{"direct": True}])


def test_replay(monkeypatch):
    record = {
        "id": "k",
        "model": MODEL,
        "attempt": 1,
        "decision": "text",
        "raw": "text",
        "finish": "stop",
    }
    monkeypatch.setattr(
        verify, "rows", lambda path: [record] if path.parent.name == "journal" else []
    )
    with pytest.raises(ValueError, match="export mismatch"):
        verify.verify_batch("write", MODEL, "", [("k", None, "")], {}, True)
    monkeypatch.setattr(verify, "rows", lambda path: [record, record])
    with pytest.raises(ValueError, match="writer history"):
        verify.verify_batch("write", MODEL, "", [("k", None, "")], {}, True)


def test_paired_overlap_excludes_request():
    from scripts.dfm16_v13.analysis import paired_overlap

    _, _, data = sample()
    assert paired_overlap(data) == 1
    for p in data:
        p["messages"][0]["content"] = "The fish moonlights at a bakery"
    assert paired_overlap(data) == 0
