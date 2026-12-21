"""Surface missing image placeholders in text-only mathematical and coding tasks."""

import re

from scripts.dfm16_v12.silo_literals import STAGE, scan
from scripts.dfm16_v12.ultra_format import STAGE as ULTRA


def classify(prompt, response):
    if prompt.count("<|turn>user") != 1 or "<image>" not in prompt:
        return None
    if (
        re.search(r"(?m)^\s*[*+-]\s*<image>[.,;]?\s*$", prompt)
        and prompt.count("<image>") >= 2
    ):
        return "missing_conditions"
    return "inspect_image"


def main():
    scan("missing-figures-01", ["image"], classify, [STAGE, ULTRA], 3)


if __name__ == "__main__":
    main()
