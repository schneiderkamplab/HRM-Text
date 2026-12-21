"""Verify a training answer against the evaluation choices, allowing reordering."""

from collections import Counter
import re

from .scan import normalize

MARKER = re.compile(r"(?<!\S)(?:\(([A-Za-z])\)|([A-Za-z])[.):\]])\s*")


def matches_choice_target(item, instruction, target):
    choices = [normalize(value) for value in item["choices"]]
    if not choices or len(choices) > 26 or not all(choices):
        return False
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: len(choices)]
    gold = set()
    for answer in item["answers"]:
        value = normalize(str(answer))
        if len(value) == 1 and value in labels:
            gold.add(choices[labels.index(value)])
        elif value in choices:
            gold.add(value)
    instruction = instruction.rsplit("<|turn>user\n", 1)[-1].split("<turn|>", 1)[0]
    target = normalize(
        re.sub(r"<turn\|>|<eos>|<bos>", "", target).rsplit("<channel|>", 1)[-1]
    )
    markers = list(MARKER.finditer(instruction))
    expected = Counter(choices)
    for first in range(len(markers) - len(choices) + 1):
        block = markers[first : first + len(choices)]
        letters = [(match[1] or match[2]).upper() for match in block]
        if set(letters) != set(labels):
            continue
        values = [
            normalize(instruction[a.end() : b.start()])
            for a, b in zip(block, block[1:])
        ]
        # Further instructions may follow the final option on another line.
        tail = instruction[block[-1].end() :].strip()
        if not tail:
            continue
        for last in {normalize(tail), normalize(tail.splitlines()[0])}:
            options = [*values, last]
            if Counter(options) == expected:
                answer_text = (
                    options[letters.index(target)] if target in letters else target
                )
                if answer_text in gold:
                    return True
    return False
