import json

import pytest

from scripts.dfm16_quota.revision_votes import classify, report


def test_rejection_takes_priority_over_missing():
    assert classify([[None, "accept"], ["accept", "reject"]]) == "reject"
    assert classify([["accept", None], [None, "accept"]]) == "missing idiom-2 logic-1"
    with pytest.raises(ValueError):
        classify([["accept"], ["accept", "accept"]])


def test_count_without_receipt_and_require_exact_ids(tmp_path):
    folder = tmp_path / "revised_30064"
    folder.mkdir()
    (tmp_path / "revised_30064-review.txt").write_text("da 30065 pass Clear.\n")
    (folder / "drafts.jsonl").write_text(json.dumps({"id": "p", "seed_id": "da-30065"}))
    for axis, first in [("idiom", None), ("logic", "accept")]:
        (folder / axis).mkdir()
        path = folder / axis / "votes.jsonl"
        path.write_text(json.dumps({"id": "p", "votes": [first, "accept"]}))
    assert report(tmp_path, tmp_path) == {("pass", "missing idiom-1"): 1}
    path.write_text(path.read_text().replace('"p"', '"q"'))
    with pytest.raises(ValueError, match="vote coverage"):
        report(tmp_path, tmp_path)
