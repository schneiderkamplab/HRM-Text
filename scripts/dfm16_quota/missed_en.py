"""First edits for English disagreements absent from earlier revision batches."""

import asyncio
import json
import sys
from pathlib import Path

from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.english_revision import check_seed
from scripts.dfm16_quota.source_repair import revise
from scripts.dfm16_quota.supplement import BOOK, HERE, register

TAG = "missed_en_30760"
ROOT = s.ROOT / TAG


def build(paths):
    edits = HERE / f"{TAG}.txt"
    deck = s.D / "seeds.jsonl"
    paths.extend(
        [
            edits,
            deck,
            HERE / "missed_en.py",
            HERE / "source_repair.py",
            HERE / "english_revision.py",
            Path("scripts/dfm16_ten/source.py"),
        ]
    )
    changes = [line.split("|") for line in edits.read_text().splitlines()]
    wanted = {line[0] for line in changes}
    with deck.open() as stream:
        seeds = {p["id"]: p for p in map(json.loads, stream) if p["id"] in wanted}
    data = []
    for key, *pairs in changes:
        start = int(key.removeprefix("en-")) // 8 * 8
        name = f"source_{start}"
        ledger = BOOK / name / "ledger.jsonl"
        originals = s.ROOT / name / "en" / "drafts.jsonl"
        prior = s.ROOT / f"english_revision_{start}" / "drafts.jsonl"
        paths.extend([ledger, originals, prior])
        (p,) = [x for x in s.read(originals) if x["seed_id"] == key]
        (row,) = [r for r in s.read(ledger) if r["id"] == p["id"]]
        if any(x["parent"] == p["id"] for x in s.read(prior)):
            raise ValueError(("already revised", key))
        q = revise(p, row, pairs)
        check_seed(seeds.pop(key), q)
        if set(s.flags(q)) - {"compound", "possible-cliffhanger"}:
            raise ValueError((key, s.flags(q)))
        data.append(q)
    if not data:
        raise ValueError("empty")
    return data


def jobs(data):
    return s.jobs(ROOT, data, "en")


async def audit():
    data = await asyncio.to_thread(build, [])
    await asyncio.to_thread(ROOT.mkdir, exist_ok=True)
    await asyncio.to_thread(s.write, ROOT / "drafts.jsonl", data)
    for axis, items, prompt in jobs(data):
        await asyncio.to_thread(axis.mkdir, exist_ok=True)
        if not await asyncio.to_thread((axis / "votes.jsonl").exists):
            votes = await s.review(axis, items, prompt)
            await asyncio.to_thread(
                s.write,
                axis / "votes.jsonl",
                [{"id": k, "votes": v} for k, v in votes.items()],
            )
        await asyncio.to_thread(s.old.build.verify_votes, axis, items, prompt)


def reconcile(paths):
    data = build(paths)
    if data != s.read(ROOT / "drafts.jsonl"):
        raise ValueError("draft drift")
    labels = HERE / f"{TAG}-review.txt"
    notes = admit.notes(labels)
    paths.append(labels)
    paths.extend(x for x in ROOT.rglob("*") if x.is_file())
    checks = [s.old.build.verify_votes(*j) for j in jobs(data)]
    if len(checks) != 2:
        raise ValueError("axes")
    for p in data:
        i = int(p["seed_id"][3:])
        label, note = notes.pop(("en", i))
        yield (
            p,
            {
                "lang": "en",
                "index": i,
                "parent": p["parent"],
                "id": p["id"],
                "manual": label,
                "note": note,
                "votes": [v[p["id"]] for v in checks],
            },
        )
    if notes:
        raise ValueError("labels")


if __name__ == "__main__":
    if sys.argv[1:] == ["audit"]:
        asyncio.run(audit())
    elif sys.argv[1:] == ["register"]:
        register(TAG, reconcile)
    elif sys.argv[1:] == ["preview"]:
        for p in build([]):
            print(p["seed_id"], "|".join(m["content"] for m in p["messages"]))
    else:
        raise ValueError(sys.argv)
