"""One documented revision per excluded source dialogue, with new votes."""

import asyncio
import sys
from functools import partial

from dfm12.io import digest
from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import BOOK, HERE, register


def revise(p, previous, changes):
    if (
        previous["id"] != p["id"]
        or previous["lang"] != p["language"]
        or p["seed_id"] != f"{previous['lang']}-{previous['index']}"
        or previous["action"] not in ("edit", "review-disagreement")
        or previous["parent"] != p["seed_sha"]
    ):
        raise ValueError("ineligible parent")
    turns = [dict(m) for m in p["messages"]]
    for old, new in zip(changes[::2], changes[1::2], strict=True):
        if not old or old == new or not any(old in m["content"] for m in turns):
            raise ValueError(old)
        for m in turns:
            m["content"] = m["content"].replace(old, new)
    if turns == p["messages"] or any(not m["content"].strip() for m in turns):
        raise ValueError("empty revision")
    return {**p, "messages": turns, "id": digest([p["id"], turns]), "parent": p["id"]}


def build(start):
    name = f"source_{start}"
    tag = f"revised_{start}"
    parent = BOOK / name / "ledger.jsonl"
    edits = HERE / f"{tag}.txt"
    originals = s.ROOT / name / "da" / "drafts.jsonl"
    parents = {r["id"]: r for r in s.read(parent)}
    source = {p["seed_id"]: p for p in s.read(originals)}
    data = []
    for line in edits.read_text().splitlines():
        key, *changes = line.split("|")
        p = source.pop(key)
        q = revise(p, parents[p["id"]], changes)
        if set(s.flags(q)) - {"compound", "possible-cliffhanger"}:
            raise ValueError((key, s.flags(q)))
        data.append(q)
    if not data:
        raise ValueError("empty")
    return s.ROOT / tag, data, [parent, edits, originals, HERE / "source_repair.py"]


async def audit(start):
    root, data, _ = await asyncio.to_thread(build, start)
    root.mkdir(exist_ok=True)
    await asyncio.to_thread(s.write, root / "drafts.jsonl", data)
    for axis, items, prompt in s.jobs(root, data, "da"):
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
    labels = HERE / f"revised_{start}-review.txt"
    notes = admit.notes(labels)
    paths.extend([*inputs, labels])
    paths.extend(f for f in root.rglob("*") if f.is_file())
    if data != s.read(root / "drafts.jsonl"):
        raise ValueError("draft drift")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(root, data, "da")]
    if len(checks) != 2:
        raise ValueError("axes")
    for p in data:
        i = int(p["seed_id"][3:])
        label, note = notes.pop(("da", i))
        yield (
            p,
            {
                "lang": "da",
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
        register(f"revised_{start}", partial(reconcile, start=start))
    else:
        raise ValueError(action)
