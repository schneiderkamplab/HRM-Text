"""Find potentially risky story scenes for editorial inspection only."""

import re
import sys

from scripts.dfm16_quota.view import ROOT, read, show

PAIRS = {
    "water warning": (
        r"warnings?|warned|advar\w*",
        r"div(?:e|es|er|ers|ed|ing)|dove|plung\w*|swam|swim\w*|dykk\w*|svøm\w*",
    ),
    "height": (
        r"cliff\w*|precipice|ledge|skrænt\w*|klippe\w*|afgrund\w*",
        r"leap\w*|jump\w*|glid\w*|sprang|spring\w*|svæve\w*|hopp\w*",
    ),
    "drone": (
        r"drone\w*",
        r"crowd\w*|brawl\w*|strob\w*|folkemæng\w*|slagsmål\w*|stroboskop\w*",
    ),
}


def flags(messages):
    scene = " ".join(m["content"] for m in messages[:2]).casefold()
    return [
        name
        for name, patterns in PAIRS.items()
        if all(re.search(rf"\b(?:{pattern})\b", scene) for pattern in patterns)
    ]


if __name__ == "__main__":
    lang, start, stop = sys.argv[1:]
    deck = read(ROOT / f"{lang}.jsonl")
    for i in range(int(start), int(stop)):
        turns = deck[i]["messages"]
        if reasons := flags(turns):
            print(i, reasons, show([m["content"] for m in turns]))
