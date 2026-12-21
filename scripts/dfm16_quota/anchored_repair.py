"""Reaudit edited fixed-request stories, keeping the generated turn when a field is empty."""

import asyncio
import sys
from copy import deepcopy

from dfm12.io import digest
from scripts.dfm16_quota import admit, anchored_report
from scripts.dfm16_quota import anchored as test
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register

OUT = s.ROOT / "anchored-edited-01"


def drafts(lang):
    data = s.read(test.OUT / lang / "write/drafts.jsonl")
    labels = admit.notes(HERE / "anchored.txt")
    edits = {}
    for line in (HERE / "anchored-edits.tsv").read_text().splitlines():
        key, *turns = line.split("|")
        if key in edits or len(turns) != 3 or key[:2] not in test.BASE:
            raise ValueError(key)
        if key.startswith(lang + "-"):
            edits[key] = turns
    batch = []
    for p in data:
        key = p["seed_id"]
        i = int(key[3:])
        if labels[lang, i][0] != "edit":
            continue
        m = deepcopy(p["messages"])
        for turn, change in zip(m[1:], edits.pop(key), strict=True):
            if change:
                turn["content"] = change
        q = {
            **p,
            "messages": m,
            "review_index": i,
            "parent": p["id"],
            "author": "assistant-editor",
            "draft_author": p["author"],
            "id": digest([p["id"], m]),
        }
        if (
            p["language"] != lang
            or p["messages"] == m
            or set(s.flags(q)) - {"compound", "possible-cliffhanger"}
        ):
            raise ValueError((key, s.flags(q)))
        batch.append(q)
    if edits or not batch:
        raise ValueError(edits)
    return batch


async def audit():
    for lang in test.BASE:
        batch = await asyncio.to_thread(drafts, lang)
        folder = OUT / lang
        folder.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(s.write, folder / "drafts.jsonl", batch)
        for axis, items, prompt in s.jobs(folder, batch, lang):
            axis.mkdir(exist_ok=True)
            if not (axis / "votes.jsonl").exists():
                votes = await s.review(axis, items, prompt)
                await asyncio.to_thread(
                    s.write,
                    axis / "votes.jsonl",
                    [{"id": k, "votes": r} for k, r in votes.items()],
                )
            await asyncio.to_thread(s.old.build.verify_votes, axis, items, prompt)


def reconcile(paths):
    anchored_report.replay()
    labels = admit.notes(HERE / "anchored-edited.txt")
    paths.extend(
        HERE / name
        for name in [
            "anchored.py",
            "anchored-edits.tsv",
            "anchored_report.py",
            "anchored_repair.py",
            "anchored.txt",
            "briefs.py",
            "paired.py",
            "anchored-edited.txt",
            "pilot.py",
        ]
    )
    for lang in test.BASE:
        data = drafts(lang)
        folder = OUT / lang
        if data != s.read(folder / "drafts.jsonl"):
            raise ValueError("draft drift")
        checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
        if len(checks) != 2:
            raise ValueError("axes")
        for q in data:
            i = q["review_index"]
            label, note = labels.pop((lang, i))
            yield (
                q,
                {
                    "lang": lang,
                    "index": i,
                    "parent": q["parent"],
                    "id": q["id"],
                    "manual": label,
                    "note": note,
                    "votes": [v[q["id"]] for v in checks],
                },
            )
    if labels:
        raise ValueError("unused labels")
    for folder in (OUT, test.OUT):
        paths.extend(f for f in folder.rglob("*") if f.is_file())


if __name__ == "__main__":
    if sys.argv[1:] == ["audit"]:
        asyncio.run(audit())
    elif sys.argv[1:] == ["register"]:
        register("anchored_edits", reconcile)
    elif sys.argv[1:] == ["read"]:
        for lang in test.BASE:
            for q in drafts(lang):
                print(
                    lang,
                    q["review_index"],
                    "|".join(m["content"] for m in q["messages"]),
                )
    else:
        raise ValueError("expected audit, register or read")
