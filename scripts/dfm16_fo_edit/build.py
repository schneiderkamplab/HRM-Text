"""Replay assistant editorial decisions against the frozen Faroese preview."""

import asyncio
import json
import re
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

from scripts.dfm16_fo_edit.reserve import BASE, read, reserve
from scripts.dfm16_recovery.fo import CHECK, make
from scripts.dfm16_ten.edition import (
    export,
    file_hash,
    immutable,
    immutable_rows,
    normalized,
)
from scripts.dfm16_ten.judge import digest, review

DIR = Path(__file__).parent
OUT = BASE.parents[1] / "fo-editorial-01"
PIN = "5ba2bc5cb141856000d85680bf4b909fd94aa7bdddbcbe71048d13d22c8f8c64"


def notes():
    first = 1
    actions = {}
    for line in (DIR / "review.txt").read_text().splitlines():
        if line.startswith("@"):
            end = int(line[1:])
            if end < first or max(actions) > end:
                raise ValueError(line)
            for i in range(first, end + 1):
                actions.setdefault(i, "keep")
            first = end + 1
        else:
            k, v = line.split(" ", 1)
            if int(k) < first or int(k) in actions:
                raise ValueError(line)
            actions[int(k)] = v
    if first != 1941:
        raise ValueError("incomplete")
    return actions


def apply(p, note):
    s = p["reference"]
    en = p["messages"][1]["content"] if p["language"] == "en" else ""
    if note != "keep":
        for op in note.split(";"):
            old, new = op.split(">")
            if not old or old == new or old not in s + en:
                raise ValueError(op)
            s = s.replace(old, new)
            en = en.replace(old, new)
    pair = make(p["head"], s, en)
    if not pair or re.search("[а-яА-Я]|  |�", s):
        raise ValueError(s)
    if note == "keep" and tuple(m["content"] for m in p["messages"]) != pair:
        raise ValueError(p)
    return {
        **p,
        "id": digest(pair),
        "family": digest(s),
        "reference": s,
        "messages": [
            {"role": r, "content": t}
            for r, t in zip(("user", "assistant"), pair, strict=True)
        ],
    }


def build():
    if file_hash(BASE / "final/edition-packets.jsonl") != PIN:
        raise ValueError("parent")
    a = notes()
    pool = reserve()
    choices = defaultdict(deque)
    for k in map(int, (DIR / "picks.txt").read_text().split()):
        choices[pool[k]["head"]].append(k)
    output = []
    trace = []
    for i, old in enumerate(read("final/edition-packets.jsonl"), 1):
        p = old
        note = a[i]
        action = "keep" if note == "keep" else "repair"
        if note.startswith("!") and ">" not in note:
            k = choices[p["head"]].popleft()
            p = pool[k]
            action = "replace"
            note = {
                89: "táið>tá ið",
                149: "Táið>Tá ið",
                54: "framtíðar felagsskap>framtíðarfelagsskap",
                234: "afturat áðrenn>afturat, áðrenn",
                375: "árið ið>árið, ið",
                588: "uppá>upp á",
                439: "búskapinum og>búskapinum, og",
            }.get(k, "keep")
        r = apply(p, note)
        r.update(parent=old["id"], replaces=old["replaces"], editorial=action)
        trace.append(
            {
                "row": i,
                "original": old["id"],
                "action": action,
                "decision": a[i],
                "source": p["id"],
                "edits": note,
                "final": r["id"],
            }
        )
        output.append(r)
    for seq in (
        [p["id"] for p in output],
        [normalized(p["messages"][0]["content"]) for p in output],
        [p["family"] for p in output],
        [tuple(p["replaces"]["coord"]) for p in output],
    ):
        if len(set(seq)) != 1940:
            raise ValueError("duplicate")
    return output, trace


async def main():
    data, trace = build()
    print(Counter(p["action"] for p in trace))
    OUT.mkdir(exist_ok=True)
    immutable_rows(OUT / "review.jsonl", trace)
    immutable_rows(OUT / "drafts.jsonl", data)
    if "audit" in sys.argv:
        items = [
            (
                p["id"],
                None,
                json.dumps(
                    [p["reference"], *[m["content"] for m in p["messages"]]],
                    ensure_ascii=False,
                ),
            )
            for p in data
            if p["id"] != p["parent"]
        ]
        votes = await review(OUT / "audit", items, CHECK)
        bad = [
            r["row"]
            for r in trace
            if r["final"] in votes and votes[r["final"]] != ["accept"] * 2
        ]
        print(len(bad), bad)
        immutable(OUT / "disagreements.json", bad)
    if "export" in sys.argv:
        export(data, OUT / "candidate")


if __name__ == "__main__":
    asyncio.run(main())
