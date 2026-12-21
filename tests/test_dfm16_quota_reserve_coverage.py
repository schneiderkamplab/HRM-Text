import pytest

from scripts.dfm16_quota.reserve_coverage import reconcile


def test_reserve_coverage_checks_source_identity_order_and_completeness():
    expected = [(6, "a"), (20, "b")]
    rows = [
        {"index": i, "original": k, "first_read": "edit", "action": "selected"}
        for i, k in expected
    ]
    assert reconcile(expected, rows) == {("edit", "selected"): 2}
    for bad in (rows[:1], rows[::-1], rows * 2, [rows[0], dict(rows[1], original="c")]):
        with pytest.raises(ValueError):
            reconcile(expected, bad)
