import json

import pytest

from scripts.dfm16_quota.coverage_report import report


def add(book, n, folder, *rows):
    (book / folder).mkdir()
    (book / folder / "ledger.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows)
    )
    (book / f"{n:05}.jsonl").write_text(json.dumps({"folder": folder}))


def test_coverage_counts_only_registered_rows_and_checks_lineage(tmp_path):
    original = {
        "lang": "da",
        "index": 1792,
        "id": "a",
        "manual": "edit",
        "action": "edit",
    }
    repair = {
        "lang": "da",
        "index": 1792,
        "parent": "a",
        "action": "review-disagreement",
    }
    add(tmp_path, 0, "patch26", repair)
    add(tmp_path, 1, "01792-da", original, dict(original, id="b", index=1808))
    add(tmp_path, 2, "patch28", dict(repair, parent="b", index=1808))
    (tmp_path / "00002.jsonl").unlink()
    result = report(tmp_path, "da", 1792)
    assert result["unregistered"] == [1808]
    assert result["repairs"] == {"review-disagreement": 1}
    add(tmp_path, 2, "patch29", dict(repair, parent="b", index=1807))
    with pytest.raises(ValueError, match="match original"):
        report(tmp_path, "da", 1792)
    add(tmp_path, 3, "patch30", repair)
    with pytest.raises(ValueError, match="duplicate repair"):
        report(tmp_path, "da", 1792)
