import pytest

from dfm12.io import digest
from scripts.dfm16_v12.tool_deliverables import contexts
from scripts.dfm16_v12.tool_delivery_patch import disposition


def test_pending_call_cannot_use_next_user_answer():
    m = [
        {"role": "user"},
        {"role": "tool", "content": '{"boundary":"..."}'},
        {"role": "assistant", "tool_calls": [{}]},
        {"role": "user"},
        {"role": "assistant", "content": "Done"},
    ]
    issue = [1, "boundary_placeholder", ["boundary"], digest("...")]
    assert contexts(m, [issue]) == {(0, None): [issue]}
    m[2] = {"role": "assistant", "content": "Here"}
    assert contexts(m, [issue]) == {(0, 2): [issue]}
    issue[-1] = digest("wrong")
    with pytest.raises(ValueError):
        contexts(m, [issue])


def test_rejected_prefix_and_unresolved_call():
    v = {"a": "clear", "b": "reject"}
    target = ["a", "target", [1]]
    assert disposition([target], v) == "clear"
    assert disposition([target, ["b", "history", [2]]], v) == "reject"
    assert disposition([target, [None, "pending_call", [2]]], v) == "pending_call"
    with pytest.raises(ValueError):
        disposition([[None, "history", [1]]], v)
