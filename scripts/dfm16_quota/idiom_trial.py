"""Diagnostic only. Compare a stricter output instruction on the same Danish texts."""

import asyncio
from collections import Counter

from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s

ROOT = s.ROOT / "idiom-format-trial-01"
PROMPT = s.CHECK["idiom"]["da"].removesuffix("Svar kun accept eller reject.") + (
    "Output exactly one lowercase English word. If all four turns pass, output accept. "
    "If any turn fails, output reject. No punctuation or explanation."
)


def sample():
    items, old, labels = [], {}, {}
    for start in (30064, 30072, 30080):
        folder = s.ROOT / f"source_{start}" / "da"
        data = s.read(folder / "drafts.jsonl")
        axis, batch, prompt = next(s.jobs(folder, data, "da"))
        if axis.name != "idiom" or len(batch) != 8:
            raise ValueError(folder)
        old.update(s.old.build.verify_votes(axis, batch, prompt))
        notes = admit.notes(admit.HERE / f"source_{start}-review.txt")
        for p in data:
            labels[p["id"]] = notes["da", int(p["seed_id"][3:])][0]
        items.extend(batch)
    if len(old) != len(items) or old.keys() != labels.keys():
        raise ValueError("inconsistent diagnostic sample")
    ROOT.mkdir(exist_ok=True)
    return items, old, labels


async def run():
    items, old, labels = await asyncio.to_thread(sample)
    path = ROOT / "votes.jsonl"
    if not await asyncio.to_thread(path.exists):
        votes = await s.review(ROOT, items, PROMPT)
        await asyncio.to_thread(
            s.write, path, [{"id": k, "votes": v} for k, v in votes.items()]
        )
    trial = await asyncio.to_thread(s.old.build.verify_votes, ROOT, items, PROMPT)
    for i, model in enumerate(s.old.build.MODELS):
        print(model, Counter((old[k][i], trial[k][i], labels[k]) for k in old))
    for name, votes in (("original", old), ("trial", trial)):
        print(
            name,
            Counter(labels[k] for k, v in votes.items() if v == ["accept", "accept"]),
        )


if __name__ == "__main__":
    asyncio.run(run())
