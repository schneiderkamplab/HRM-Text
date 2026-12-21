"""Read-only, provisional view. Reconcile from complete signed-off journals before export."""

import json
import re
import sys

from scripts.dfm16_jury.sample import D, read
from scripts.dfm16_jury.view import show

ROOT = D.parent / "quota-01"


def danish_warnings(story):
    # Observed forms only. "kedede", "så så" and "de de" can all be grammatical.
    return re.findall(
        r"\b(?:skvulpedede|passedede|vredede|det vande|sammen sammen|bladrenes|tronsstol)\b",
        story.casefold(),
    )


def ending_warning(story):
    words = re.findall(r"[^\W\d_]+", story.casefold())
    return bool(
        {"whisper", "whispers", "whispering", "whispered"}.intersection(words[-12:])
    )


def pending(lang, offset):
    deck = read(ROOT / f"{lang}.jsonl")
    folder = ROOT / f"{offset:05}-{lang}"
    checks = []
    for axis in (("idiom" if lang == "da" else "reader"), "logic"):
        files = list((folder / axis / "journal").glob("*.jsonl"))
        if len(files) != 2:
            return
        for path in files:
            votes = {}
            for line in path.open():
                if not line.endswith("\n"):
                    break
                r = json.loads(line)
                votes[r["id"]] = r["decision"]
            checks.append(votes)
    for i, p in enumerate(deck[offset : offset + 256], offset):
        if all(v.get(p["id"]) == "accept" for v in checks):
            yield i, p


if __name__ == "__main__":
    lang, start, stop = sys.argv[1:]
    for i, p in pending(lang, int(start) // 256 * 256):
        if int(start) <= i < int(stop):
            if lang == "da" and (
                warnings := danish_warnings(
                    "\n".join(m["content"] for m in p["messages"][:2])
                )
            ):
                print("[check", *warnings, "]", end=" ")
            if lang == "en" and ending_warning(p["messages"][1]["content"]):
                print("[review repeated ending]", end=" ")
            print(i, show([m["content"] for m in p["messages"]]))
