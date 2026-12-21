"""Recover a four-way choice block with its spans and explicit label mapping."""

import re

MARKERS = re.compile(
    r"(?:^\s*([A-D])\s*[.):\]]\s*|(?<!\S)\(([A-D])\)\s*)", re.MULTILINE
)


def choice_block(text):
    markers = list(MARKERS.finditer(text))
    for start in range(len(markers) - 3):
        group = markers[start : start + 4]
        labels = [m.group(1) or m.group(2) for m in group]
        if labels != list("ABCD"):
            continue
        end = text.find("\n", group[-1].end())
        if end == -1:
            end = len(text)
        values = [
            text[m.end() : group[i + 1].start() if i < 3 else end].strip()
            for i, m in enumerate(group)
        ]
        if all(values):
            yield group[0].start(), end, dict(zip(labels, values))
