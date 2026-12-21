"""Recheck English source edits against the original seed before new reviews."""

import asyncio
import json
import sys
from functools import partial
from pathlib import Path

from dfm12.io import digest
from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.source_repair import revise
from scripts.dfm16_quota.supplement import BOOK, HERE, register
from scripts.dfm16_ten.source import unpack


def check_seed(seed, row):
    if (
        seed["id"] != row["seed_id"]
        or seed["language"] != "en"
        or digest(seed["seed"]) != row["seed_sha"]
        or seed["family"] != row["family"]
    ):
        raise ValueError("seed mismatch")
    raw = "\n###\n".join(m["content"] for m in row["messages"])
    parsed = unpack({**seed, "task": row["task"]}, "edit", raw, "assistant-editor")
    if not parsed or parsed["messages"] != row["messages"]:
        raise ValueError(("source or format", seed["id"]))


def build(start):
    name = f"source_{start}"
    tag = f"english_revision_{start}"
    parent = BOOK / name / "ledger.jsonl"
    edits = HERE / f"{tag}.txt"
    originals = s.ROOT / name / "en" / "drafts.jsonl"
    parents = {r["id"]: r for r in s.read(parent)}
    source = {p["seed_id"]: p for p in s.read(originals)}
    deck = s.D / "seeds.jsonl"
    with deck.open() as stream:
        seeds = {q["id"]: q for q in map(json.loads, stream) if q["id"] in source}
    data = []
    for line in edits.read_text().splitlines():
        key, *changes = line.split("|")
        p = source.pop(key)
        q = revise(p, parents[p["id"]], changes)
        check_seed(seeds[key], q)
        if set(s.flags(q)) - {"compound", "possible-cliffhanger"}:
            raise ValueError((key, s.flags(q)))
        data.append(q)
    if not data:
        raise ValueError("empty")
    return (
        s.ROOT / tag,
        data,
        [
            parent,
            edits,
            originals,
            deck,
            HERE / "source_repair.py",
            HERE / "english_revision.py",
            Path("scripts/dfm16_ten/source.py"),
        ],
    )


async def audit(start):
    root, data, _ = await asyncio.to_thread(build, start)
    root.mkdir(exist_ok=True)
    await asyncio.to_thread(s.write, root / "drafts.jsonl", data)
    for axis, items, prompt in s.jobs(root, data, "en"):
        axis.mkdir(exist_ok=True)
        if not (axis / "votes.jsonl").exists():
            votes = await s.review(axis, items, prompt)
            await asyncio.to_thread(
                s.write,
                axis / "votes.jsonl",
                [{"id": k, "votes": v} for k, v in votes.items()],
            )
        await asyncio.to_thread(s.old.build.verify_votes, axis, items, prompt)


def reconcile(paths, start):
    root, data, inputs = build(start)
    labels = HERE / f"english_revision_{start}-review.txt"
    notes = admit.notes(labels)
    paths.extend([*inputs, labels])
    paths.extend(f for f in root.rglob("*") if f.is_file())
    if data != s.read(root / "drafts.jsonl"):
        raise ValueError("draft drift")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(root, data, "en")]
    if len(checks) != 2:
        raise ValueError("axes")
    for p in data:
        i = int(p["seed_id"][3:])
        label, note = notes.pop(("en", i))
        yield (
            p,
            {
                "lang": "en",
                "parent": p["parent"],
                "index": i,
                "id": p["id"],
                "manual": label,
                "note": note,
                "votes": [v[p["id"]] for v in checks],
            },
        )
    if notes:
        raise ValueError("extra labels")


if __name__ == "__main__":
    action, n = sys.argv[1:]
    start = int(n)
    if action == "audit":
        asyncio.run(audit(start))
    elif action == "register":
        register(f"english_revision_{start}", partial(reconcile, start=start))
    else:
        raise ValueError(action)
