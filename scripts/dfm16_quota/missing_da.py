"""Reconcile earlier Danish reviews, including batches with no selections."""

import asyncio
import sys

from dfm12.io import digest
from scripts.dfm16_quota import admit, source_repair
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register

TAG = "missing_da_30776"
ROOT = s.ROOT / TAG


def eligible(row):
    return (
        row["lang"] == "da"
        and row["manual"] in {"pass", "edit"}
        and row["votes"] == [[None, "accept"], ["accept", "accept"]]
    )


def build(paths):
    edits = HERE / f"{TAG}.txt"
    earlier = s.ROOT / "second_da_30664" / "drafts.jsonl"
    used = {p["parent"] for p in s.read(earlier)}
    paths.extend([edits, earlier, HERE / "missing_da.py", HERE / "source_repair.py"])
    data = {}
    groups = {}
    for line in edits.read_text().splitlines():
        key, *changes = line.split("|")
        i = int(key.removeprefix("da-"))
        start = i // 8 * 8
        if start not in groups:
            groups[start] = list(source_repair.reconcile(paths, start))
        ((p, row),) = [(p, r) for p, r in groups[start] if p["seed_id"] == key]
        if (
            not eligible(row)
            or i in data
            or p["id"] in used
            or row["index"] != i
            or p["id"] != digest([p["parent"], p["messages"]])
        ):
            raise ValueError(key)
        turns = [dict(m) for m in p["messages"]]
        for old, new in zip(changes[::2], changes[1::2], strict=True):
            if (
                not old
                or old == new
                or sum(m["content"].count(old) for m in turns) != 1
            ):
                raise ValueError((key, old))
            for m in turns:
                m["content"] = m["content"].replace(old, new)
        q = {**p, "id": digest([p["id"], turns]), "parent": p["id"], "messages": turns}
        if (
            turns == p["messages"]
            or any(not m["content"].strip() for m in turns)
            or set(s.flags(q)) - {"compound", "possible-cliffhanger"}
        ):
            raise ValueError((key, s.flags(q)))
        data[i] = q
    return list(data.values())


def jobs(data):
    return s.jobs(ROOT, data, "da")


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
        label, note = notes.pop(("da", i))
        yield (
            p,
            {
                "lang": "da",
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
