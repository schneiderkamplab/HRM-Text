"""Reaudit manually restored conversations from the paired development sample."""

import asyncio
import sys
from copy import deepcopy

from dfm12.io import digest
from scripts.dfm16_quota import admit, paired_report
from scripts.dfm16_quota import paired as test
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.paired_edits import EDITS
from scripts.dfm16_quota.supplement import HERE, register

OUT = s.ROOT / "paired-edited-01"


def drafts(lang):
    data = s.read(test.OUT / lang / "blind.jsonl")
    labels = admit.notes(HERE / f"paired-{lang}.txt")
    batch = []
    families = set()
    for i, (prompt, changes) in EDITS[lang].items():
        p = data[i]
        if (
            labels[lang, i][0] == "hold"
            or p["language"] != lang
            or p["family"] in families
        ):
            raise ValueError((lang, i))
        families.add(p["family"])
        m = deepcopy(p["messages"])
        m[0]["content"] = prompt
        for old, new in changes:
            if not any(old in v["content"] for v in m[1:]):
                raise ValueError((lang, i, old))
            for v in m[1:]:
                v["content"] = v["content"].replace(old, new)
        q = {
            **p,
            "messages": m,
            "review_index": i,
            "parent": p["id"],
            "author": "assistant-editor",
            "draft_author": p["author"],
            "id": digest([p["id"], m]),
        }
        if p["messages"] == m or set(s.flags(q)) - {"compound", "possible-cliffhanger"}:
            raise ValueError((lang, i, s.flags(q)))
        batch.append(q)
    return batch


async def audit():
    for lang in EDITS:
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
    labels = admit.notes(HERE / "paired-edited.txt")
    paths.extend(
        HERE / name
        for name in [
            "paired.py",
            "paired_edits.py",
            "paired_report.py",
            "paired_repair.py",
            "paired-da.txt",
            "paired-en.txt",
            "paired-edited.txt",
            "pilot.py",
        ]
    )
    for lang in EDITS:
        paired_report.evaluate(lang)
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
        register("paired_edits", reconcile)
    elif sys.argv[1:] == ["read"]:
        for lang in EDITS:
            for q in drafts(lang):
                print(
                    lang,
                    q["review_index"],
                    "|".join(m["content"] for m in q["messages"]),
                )
    else:
        raise ValueError("expected audit, register or read")
