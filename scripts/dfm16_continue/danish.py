"""Read-only v2 parent. New Danish editorial supplement."""

import asyncio
import sys

from dfm12.io import digest, file_hash
from scripts.dfm16_continue.patches import PATCH, TITLES
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_jury.rules import flags
from scripts.dfm16_jury.sample import OUT, D, read, write
from scripts.dfm16_rescue import variety
from scripts.dfm16_rescue.seal import MANIFEST
from scripts.dfm16_ten.editor import CHECK
from scripts.dfm16_ten.judge import review

ROOT = OUT.parent / "danish-02"
PIN = "f2a6d46394bd673765981c36b053109a97e7cbcc2b5713215bf1776091f6acc1"


def candidates():
    if file_hash(MANIFEST) != PIN:
        raise ValueError("parent")
    reviewed = read(OUT / "reviewed.jsonl")
    source = read(D / "selection.jsonl")
    ledger = {r["id"]: r for r in read(variety.FOLDER / "ledger.jsonl")}
    if set(TITLES) != {
        p["i"] for p in reviewed[:600] if "double-request" in p["flags"]
    }:
        raise ValueError("title coverage")
    for i, changes in PATCH.items():
        r = reviewed[i - 1]
        decision = ledger[r["id"]]
        p = source[decision["line"] - 1]
        if (
            r["i"] != i
            or r["fold"] != "dev"
            or r["label"] == "clean"
            or decision["action"] != "excluded"
            or p["id"] != r["id"]
            or p["language"] != "da"
            or p["messages"] != r["messages"]
        ):
            raise ValueError(i)
        m = apply(p, changes)
        if i in TITLES:
            m[0]["content"] = TITLES[i]
        q = {
            **p,
            "review_index": i,
            "messages": m,
            "id": digest([p["id"], m]),
            "parent": p["id"],
            "draft_author": p["author"],
            "author": "assistant-editor",
        }
        if set(flags(q)) & {
            "double-request",
            "follow",
            "hint",
            "morphology",
            "diction",
            "comma",
        }:
            raise ValueError((i, flags(q)))
        yield q


def jobs(data, folder=ROOT):
    items = [(p["id"], None, [m["content"] for m in p["messages"]]) for p in data]
    for tag, v in CHECK.items():
        yield folder / tag, items, v["da"]


async def run(folder=ROOT):
    data = list(candidates())
    if folder != ROOT:
        data = list(revisions(data))
    folder.mkdir(exist_ok=True)
    write(folder / "candidates.jsonl", data)
    for axis, items, prompt in jobs(data, folder):
        axis.mkdir(exist_ok=True)
        votes = await review(axis, items, prompt)
        write(axis / "votes.jsonl", [{"id": k, "votes": v} for k, v in votes.items()])


SECOND = {
    529: ("i den fugtige muld", "på jorden"),
    43: ('"', "»"),
    53: (
        "Mille tog en dyb indånding og tog en bakke og satte æblebådene ved siden af brødet.",
        "Mille tog en dyb indånding. Så lagde hun æblebådene ved siden af brødet på en af bakkerne.",
    ),
    63: ("går?«.", "går?«"),
    71: ('"', "»"),
    77: ("Undskyld.«.", "Undskyld.«"),
}


def revisions(data):
    for p in data:
        i = p["review_index"]
        if i not in SECOND:
            continue
        old, new = SECOND[i]
        s = p["messages"][1]["content"]
        if old == '"':
            import re

            t = re.sub('"([^"]+)"', r"»\1«", s).replace("!«.", "!«")
        else:
            t = s.replace(old, new)
        if s == t:
            raise ValueError(i)
        m = [dict(x) for x in p["messages"]]
        m[1]["content"] = t
        yield {**p, "messages": m, "previous": p["id"], "id": digest([p["parent"], m])}


if __name__ == "__main__":
    asyncio.run(run({"first": ROOT, "second": ROOT / "second"}[sys.argv[1]]))
