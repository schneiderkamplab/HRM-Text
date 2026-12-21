"""Second editorial pass for a single unresolved Danish idiom vote."""

import asyncio
import sys

from dfm12.io import digest
from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import BOOK, HERE, register

TAG = "idiom_edits_30864"
ROOT = s.ROOT / TAG


def eligible(row):
    return (
        row["lang"] == "da"
        and row["manual"] == "pass"
        and row["action"] == "review-disagreement"
        and len(row["votes"]) == 2
        and row["votes"][1] == ["accept", "accept"]
        and row["votes"][0]
        in (
            ["accept", "reject"],
            ["reject", "accept"],
            [None, "accept"],
            ["accept", None],
        )
    )


def build(paths):
    edits = HERE / f"{TAG}.txt"
    paths.extend([edits, HERE / "idiom_edits.py"])
    used = set()
    for tag in ("second_da_30664", "missing_da_30776"):
        earlier = s.ROOT / tag / "drafts.jsonl"
        paths.append(earlier)
        used.update(p["parent"] for p in s.read(earlier))
    data = {}
    for line in edits.read_text().splitlines():
        key, *changes = line.split("|")
        i = int(key.removeprefix("da-"))
        parent = f"revised_{i // 8 * 8}"
        ledger = BOOK / parent / "ledger.jsonl"
        drafts = s.ROOT / parent / "drafts.jsonl"
        paths.extend([ledger, drafts])
        (p,) = [x for x in s.read(drafts) if x["seed_id"] == key]
        (row,) = [r for r in s.read(ledger) if r["id"] == p["id"]]
        if (
            not eligible(row)
            or i in data
            or p["id"] in used
            or p["language"] != "da"
            or row["index"] != i
            or row["parent"] != p["parent"]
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
