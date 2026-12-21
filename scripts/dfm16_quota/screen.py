"""Review untouched draft families. A unanimous result only queues a manual read."""

import asyncio
from collections import Counter

from scripts.dfm16_cut.finish import old, verify
from scripts.dfm16_cut.run import OUT, D, flags, read, review, variety, write
from scripts.dfm16_ten.editor import CHECK, checks_for

ROOT = D.parent / "quota-01"


def untouched():
    seen = {p["id"] for p in read(OUT / "reviewed.jsonl")}
    excluded = {
        r["id"]
        for r in read(variety.FOLDER / "ledger.jsonl")
        if r["action"] == "excluded"
    }
    data = [p for p in read(D / "selection.jsonl") if p["id"] in excluded - seen]
    if len({p["family"] for p in data}) != len(data):
        raise ValueError("reused family")
    return data


def ordered(data, lang):
    from itertools import zip_longest

    groups = {}
    for p in data:
        if p["language"] != lang:
            continue
        if set(flags(p)) - {"compound", "possible-cliffhanger"}:
            continue
        groups.setdefault(p["task"], []).append(p)
    return [p for row in zip_longest(*groups.values()) for p in row if p]


def jobs(folder, data, lang):
    items = [(p["id"], None, [m["content"] for m in p["messages"]]) for p in data]
    for tag, v in checks_for(lang, CHECK).items():
        yield folder / tag, items, v[lang]


async def main():
    verify()
    ROOT.mkdir(exist_ok=True)
    data = untouched()
    decks = {lang: ordered(data, lang) for lang in ("da", "en")}
    print(
        Counter(p["language"] for p in data),
        {k: len(v) for k, v in decks.items()},
        flush=True,
    )
    for lang, deck in decks.items():
        write(ROOT / f"{lang}.jsonl", deck)
    for start in range(0, max(map(len, decks.values())), 256):
        for lang, deck in decks.items():
            batch = deck[start : start + 256]
            if not batch:
                continue
            folder = ROOT / f"{start:05}-{lang}"
            checks = []
            for axis, items, prompt in jobs(folder, batch, lang):
                axis.mkdir(parents=True, exist_ok=True)
                if not (axis / "votes.jsonl").exists():
                    votes = await review(axis, items, prompt)
                    write(
                        axis / "votes.jsonl",
                        [{"id": k, "votes": v} for k, v in votes.items()],
                    )
                checks.append(old.build.verify_votes(axis, items, prompt))
            queue = [
                p
                for p in batch
                if old.build.eligible(p, [c[p["id"]] for c in checks]) == "intact"
            ]
            write(folder / "manual.jsonl", queue)
            print(folder, len(queue), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
