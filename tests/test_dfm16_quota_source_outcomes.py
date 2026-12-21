import json

import pytest

from scripts.dfm16_quota.source_outcomes import reason, report


def test_rejection_takes_priority_over_missing():
    assert reason({"manual": "pass", "votes": [[None, "reject"], ["accept"] * 2]}) == (
        "pass",
        "reject",
    )


def test_registered_first_repairs_require_source_identity(tmp_path):
    original = tmp_path / "source_30064" / "ledger.jsonl"
    original.parent.mkdir()
    source = {
        "lang": "da",
        "index": 30064,
        "id": "a",
        "manual": "edit",
        "action": "edit",
        "votes": [["accept"] * 2] * 2,
    }
    original.write_text(json.dumps(source))
    group = ("da", ("edit", "accept"))
    assert report(tmp_path)[*group, "unregistered"] == 1
    revised = tmp_path / "revised_30064" / "ledger.jsonl"
    revised.parent.mkdir()
    row = {"lang": "da", "index": 30064, "parent": "a", "action": "selected"}
    revised.write_text(json.dumps(row))
    assert report(tmp_path)[*group, "selected"] == 1
    revised.write_text(json.dumps(dict(row, parent="b")))
    with pytest.raises(ValueError, match="unmatched revisions"):
        report(tmp_path)
