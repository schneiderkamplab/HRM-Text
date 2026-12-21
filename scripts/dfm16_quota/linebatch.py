"""Reconstruct, review and register source-specific line edits in either language."""

import asyncio
import sys
from functools import partial
from importlib import import_module

from dfm12.io import digest
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_quota import admit
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register


def build(tag):
    if not tag.isidentifier():
        raise ValueError(tag)
    lang, patch = import_module(f"scripts.dfm16_quota.{tag}").BATCH
    if lang not in ("da", "en"):
        raise ValueError(lang)
    source = s.read(s.ROOT / f"{lang}.jsonl")
    labels = admit.notes(HERE / "notes.tsv")
    batch = []
    for i, changes in patch.items():
        p = source[i]
        if i < 0 or labels[lang, i][0] != "edit":
            raise ValueError(i)
        try:
            m = apply(p, changes)
        except ValueError as exc:
            raise ValueError((i, str(exc))) from exc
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
            raise ValueError((i, s.flags(q)))
        batch.append(q)
    return lang, s.ROOT / tag, batch


async def audit(tag):
    lang, folder, batch = await asyncio.to_thread(build, tag)
    folder.mkdir(exist_ok=True)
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


def reconcile(paths, tag):
    lang, folder, batch = build(tag)
    file = HERE / f"{tag}.txt"
    labels = admit.notes(file)
    notes = admit.notes(HERE / "notes.tsv")
    paths.extend([file, HERE / f"{tag}.py", HERE / "linebatch.py"])
    paths.extend(p for p in folder.rglob("*") if p.is_file())
    if batch != s.read(folder / "drafts.jsonl"):
        raise ValueError("draft drift")
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, batch, lang)]
    if len(checks) != 2:
        raise ValueError("axes")
    for p in batch:
        i = p["review_index"]
        label, note = labels.pop((lang, i))
        yield (
            p,
            {
                "lang": lang,
                "index": i,
                "parent": p["parent"],
                "id": p["id"],
                "manual": label,
                "note": note,
                "finding": notes[lang, i][1],
                "votes": [v[p["id"]] for v in checks],
            },
        )
    if labels:
        raise ValueError("extra labels")


if __name__ == "__main__":
    cmd, tag = sys.argv[1:]
    if cmd == "audit":
        asyncio.run(audit(tag))
    elif cmd == "register":
        register(tag, partial(reconcile, tag=tag))
    else:
        raise ValueError(cmd)
