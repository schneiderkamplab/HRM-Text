"""Exact numeric reward for the dataset's boxed-answer prompt."""
import re
from decimal import Decimal

_FINAL = re.compile(r"\\boxed\s*\{\s*([+-]?\d{1,32}(?:[.,]\d{1,16})?)\s*\}\s*(?:\$\$?|\\\)|\\\])?\s*[.!]?\s*\Z")


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kwargs):
    match = _FINAL.search(solution_str)
    if not match:
        return 0.0
    value = match[1]
    if "," in value and data_source == "gsm_symbolic_eng":
        return 0.0
    return float(Decimal(value.replace(",", ".")) == Decimal(str(ground_truth)))
