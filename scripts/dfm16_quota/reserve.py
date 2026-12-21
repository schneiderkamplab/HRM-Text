"""Recover additional original four-vote drafts without drawing from held families."""

from collections import Counter

from scripts.dfm16_quota.screen import ROOT, D, old, read, write
from scripts.dfm16_ten import finalists
from scripts.dfm16_ten.edition import normalized


def main():
    pool, _, pins = finalists.replay(True)
    first = read(D / "selection.jsonl")
    if list(finalists.choose(pool)) != first:
        raise ValueError("selection drift")
    seen = old.blocked()

    def marks(p):
        words = finalists.w.c.words(p["messages"][1]["content"])
        keys = old.marks(p) | {("start", tuple(words[:6])), ("end", tuple(words[-6:]))}
        if p["task"] != "title":
            keys.add(("follow", normalized(p["messages"][2]["content"])))
        return keys

    for p in first:
        seen.update(marks(p))
    holds = finalists.ratings.results()[1]
    result = []
    for p in sorted(pool, key=lambda p: p["id"]):
        if p["id"] in holds or ("family", p["family"]) in seen:
            continue
        keys = marks(p)
        if not keys & seen:
            seen.update(keys)
            result.append(p)
    write(ROOT / "reserve-pins.jsonl", [pins])
    write(ROOT / "reserve.jsonl", result)
    print(Counter(p["language"] for p in result))


if __name__ == "__main__":
    main()
