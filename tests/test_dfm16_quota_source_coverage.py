import json

import pytest

from scripts.dfm16_quota.source_coverage import report


def test_attempt_is_distinct_from_acceptance(tmp_path):
    parent = tmp_path / "verified/source_30760/ledger.jsonl"
    parent.parent.mkdir(parents=True)
    record = {
        "lang": "en",
        "index": 30761,
        "id": "a",
        "action": "edit",
        "manual": "edit",
        "votes": [["accept", "accept"]] * 2,
    }
    parent.write_text(json.dumps(record))
    counts, gaps = report(tmp_path)
    assert gaps == [("en", 30761)]
    assert counts["en"]["unanimous_editor_excluded"] == 1
    draft = tmp_path / "missed_en_30760/drafts.jsonl"
    draft.parent.mkdir()
    draft.write_text('{"parent":"a"}\n')
    assert report(tmp_path) == (counts, [])
    draft.write_text(draft.read_text() * 2)
    with pytest.raises(ValueError, match="repeated first revision"):
        report(tmp_path)


def test_missing_vote_is_not_unanimous(tmp_path):
    parent = tmp_path / "verified/source_30760/ledger.jsonl"
    parent.parent.mkdir(parents=True)
    record = {
        "lang": "da",
        "index": 30760,
        "id": "b",
        "action": "review-disagreement",
        "manual": "pass",
        "votes": [[None, "accept"], ["accept", "accept"]],
    }
    parent.write_text(json.dumps(record))
    counts, gaps = report(tmp_path)
    assert counts["da"]["unanimous"] == 0
    assert gaps == [("da", 30760)]
