"""Lossless duplicate-turn references for blind editorial reading."""

import re
import sys

from scripts.dfm16_jury.sample import OUT, read


def show(r):
    q, s, f, a = r
    m = re.search("[»“](.*)[«”]", f)
    if m:
        hint = m[1]
        if a in s and hint in a and s.count(a) == 1:
            return (
                q
                + "|"
                + s.replace(a, "[" + a.replace(hint, "{" + hint + "}") + "]")
                + "|"
                + f.replace(hint, "…")
            )
        for span in re.split(r"(?<=[.!?])\s+", s):
            if hint in span and s.replace(span, "").replace("  ", " ").strip() == a:
                return (
                    q
                    + "|"
                    + s.replace(
                        span, "[-" + span.replace(hint, "{" + hint + "}") + "-]"
                    )
                    + "|"
                    + f.replace(hint, "…")
                )
    return "|".join(r)


if __name__ == "__main__":
    start, n = map(int, sys.argv[1:])
    for i, r in enumerate(read(OUT / "blind.jsonl")[start - 1 : start + n - 1], start):
        print(i, show(r).replace("\n\n", "/"))
