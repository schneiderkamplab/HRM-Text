"""Danish sentence deletion development batch."""

import asyncio
import sys
from pathlib import Path

from dfm12.io import digest
from scripts.dfm16_continue.danish import (
    OUT,
    D,
    apply,
    flags,
    jobs,
    read,
    review,
    variety,
    write,
)
from scripts.dfm16_continue.danish import ROOT as PREV
from scripts.dfm16_cut.edits import PATCH

ROOT = D.parent / "danish-03"
HERE = Path("scripts/dfm16_cut")


def candidates():
    used = {r["parent"] for r in read(PREV / "ledger.jsonl")}
    ok = {
        r["id"]
        for r in read(variety.FOLDER / "ledger.jsonl")
        if r["action"] == "excluded"
    }
    pool = {
        p["i"]: p
        for p in read(OUT / "reviewed.jsonl")[:600]
        if p["language"] == "da"
        and p["id"] in ok - used
        and p["fold"] == "dev"
        and p["task"] == "cut"
        and p["label"] == "edit"
    }
    if set(pool) != set(PATCH) | {453}:
        raise ValueError("pool")
    source = {p["id"]: p for p in read(D / "selection.jsonl")}
    for i, changes in PATCH.items():
        p = source[pool[i]["id"]]
        if p["messages"] != pool[i]["messages"]:
            raise ValueError(i)
        m = apply(p, changes)
        q = {
            **p,
            "review_index": i,
            "messages": m,
            "id": digest([p["id"], m]),
            "parent": p["id"],
            "draft_author": p["author"],
            "author": "assistant-editor",
        }
        if set(flags(q)) - {"compound"}:
            raise ValueError((i, flags(q)))
        yield q


async def audit(data):
    for axis, items, prompt in jobs(data, ROOT):
        axis.mkdir(exist_ok=True)
        votes = await review(axis, items, prompt)
        write(axis / "votes.jsonl", [{"id": k, "votes": v} for k, v in votes.items()])


if __name__ == "__main__":
    data = list(candidates())
    ROOT.mkdir(exist_ok=True)
    write(ROOT / "candidates.jsonl", data)
    if sys.argv[1] == "audit":
        asyncio.run(audit(data))
