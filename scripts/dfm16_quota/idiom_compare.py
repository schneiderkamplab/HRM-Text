"""Paired diagnostic on all later fresh Danish originals through 30671."""

import asyncio
from collections import Counter

from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.idiom_trial import PROMPT

ROOT = s.ROOT / "idiom-format-comparison-30664"


def sample():
    items, old, labels, logic = [], {}, {}, {}
    for start in range(30088, 30672, 8):
        folder = s.ROOT / f"source_{start}" / "da"
        data = s.read(folder / "drafts.jsonl")
        idiom, reason = s.jobs(folder, data, "da")
        if idiom[0].name != "idiom" or reason[0].name != "logic" or len(data) != 8:
            raise ValueError(folder)
        old.update(s.old.build.verify_votes(*idiom))
        logic.update(s.old.build.verify_votes(*reason))
        notes = admit.notes(admit.HERE / f"source_{start}-review.txt")
        for p in data:
            labels[p["id"]] = notes["da", int(p["seed_id"][3:])][0]
        items.extend(idiom[1])
    if (
        len(old) != len(items)
        or old.keys() != labels.keys()
        or logic.keys() != old.keys()
    ):
        raise ValueError("inconsistent diagnostic sample")
    ROOT.mkdir(exist_ok=True)
    return items, old, labels, logic


async def run():
    items, old, labels, logic = await asyncio.to_thread(sample)
    path = ROOT / "votes.jsonl"
    if not await asyncio.to_thread(path.exists):
        votes = await s.review(ROOT, items, PROMPT)
        await asyncio.to_thread(
            s.write, path, [{"id": k, "votes": v} for k, v in votes.items()]
        )
    trial = await asyncio.to_thread(s.old.build.verify_votes, ROOT, items, PROMPT)
    print("labels", Counter(labels.values()))
    yes = ["accept", "accept"]
    for name, votes in (("original", old), ("trial", trial)):
        print(name, Counter(tuple(v) for v in votes.values()))
        print(
            "both axes",
            Counter(
                labels[k] for k, v in votes.items() if v == yes and logic[k] == yes
            ),
        )
    print(
        "changes with logic pass",
        Counter(
            (labels[k], tuple(old[k]), tuple(trial[k]))
            for k in old
            if logic[k] == yes and old[k] != trial[k]
        ),
    )


if __name__ == "__main__":
    asyncio.run(run())
