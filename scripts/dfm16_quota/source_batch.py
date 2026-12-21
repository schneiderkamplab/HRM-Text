"""Audit manually edited source stories with individual reader requests."""

import asyncio
import sys
from functools import partial
from pathlib import Path

from dfm12.io import digest
from scripts.dfm16_quota import admit, anchored, pilot
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.supplement import HERE, register


def build(start):
    if start < 30064 or (start - 30064) % 8:
        raise ValueError(start)
    root = s.ROOT / f"source_{start}"
    lang_ids = {
        lang: [f"{lang}-{i}" for i in range(start, start + 8)] for lang in ("da", "en")
    }
    expected = {key for keys in lang_ids.values() for key in keys}
    parents = [
        s.D / "selection.jsonl",
        s.ROOT / "reserve.jsonl",
        pilot.PILOT / "seeds.jsonl",
        anchored.test.OUT / "seeds.jsonl",
        anchored.OUT / "seeds.jsonl",
    ]
    used = {q["family"] for path in parents for q in s.read(path)}
    seeds = {}
    with (s.D / "seeds.jsonl").open() as stream:
        import json

        for line in stream:
            q = json.loads(line)
            if q["id"] in expected:
                if (
                    q["id"] in seeds
                    or q["family"] in used
                    or q["family"] != digest(q["seed"])
                ):
                    raise ValueError(q["id"])
                seeds[q["id"]] = q
                used.add(q["family"])
    if seeds.keys() != expected:
        raise ValueError("missing sources")
    records = {lang: [] for lang in lang_ids}
    for line in (HERE / f"source_{start}.txt").read_text().splitlines():
        key, task, *turns = line.split("|")
        q = seeds.pop(key)
        lang = q["language"]
        if (
            task not in ("cause", "detail", "actor", "perspective", "line")
            or key not in lang_ids[lang]
            or len(turns) != 4
        ):
            raise ValueError(key)
        r = pilot.unpack(
            {**q, "task": task},
            "edit" if lang == "en" else "da",
            "\n###\n".join(turns),
            "assistant-editor",
        )
        if not r or set(s.flags(r)) - {"compound", "possible-cliffhanger"}:
            raise ValueError((key, s.flags(r) if r else "format or source overlap"))
        records[lang].append({**r, "id": digest([q["family"], r["messages"]])})
    if seeds:
        raise ValueError("missing edits")
    return root, records


async def audit(start):
    root, records = await asyncio.to_thread(build, start)
    for lang, data in records.items():
        folder = root / lang
        folder.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(s.write, folder / "drafts.jsonl", data)
        for axis, items, prompt in s.jobs(folder, data, lang):
            axis.mkdir(exist_ok=True)
            if not (axis / "votes.jsonl").exists():
                result = await s.review(axis, items, prompt)
                await asyncio.to_thread(
                    s.write,
                    axis / "votes.jsonl",
                    [{"id": k, "votes": r} for k, r in result.items()],
                )
            await asyncio.to_thread(s.old.build.verify_votes, axis, items, prompt)


def reconcile(paths, start):
    root, records = build(start)
    notes = HERE / f"source_{start}-review.txt"
    labels = admit.notes(notes)
    paths.extend(
        [
            HERE / "source_batch.py",
            HERE / f"source_{start}.txt",
            notes,
            s.D / "seeds.jsonl",
            Path("scripts/dfm16_ten/source.py"),
        ]
    )
    for lang, data in records.items():
        folder = root / lang
        if data != s.read(folder / "drafts.jsonl"):
            raise ValueError("draft drift")
        checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
        if len(checks) != 2:
            raise ValueError("axes")
        for p in data:
            i = int(p["seed_id"][3:])
            label, note = labels.pop((lang, i))
            yield (
                p,
                {
                    "lang": lang,
                    "index": i,
                    "parent": p["seed_sha"],
                    "id": p["id"],
                    "manual": label,
                    "note": note,
                    "votes": [v[p["id"]] for v in checks],
                },
            )
    if labels:
        raise ValueError("unused labels")
    paths.extend(f for f in root.rglob("*") if f.is_file())


if __name__ == "__main__":
    action, number = sys.argv[1:]
    start = int(number)
    if action == "audit":
        asyncio.run(audit(start))
    elif action == "register":
        register(f"source_{start}", partial(reconcile, start=start))
    elif action == "read":
        for data in build(start)[1].values():
            for p in data:
                print(p["seed_id"], "|".join(m["content"] for m in p["messages"]))
    else:
        raise ValueError(action)
