"""Review new material and recheck all earlier stories for causal gaps."""

import asyncio

from dfm12.io import digest, rows
from scripts.dfm16_growth.draft import DIR, ROOT, briefs, w
from scripts.dfm16_growth.stress import PROMPT, old
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v13.expansion import collection as c


def read(name):
    for line in (DIR / name).read_text().splitlines():
        yield line.replace("\\n", "\n").split("\t")


def followup(task, story, value):
    if task == "edit":
        before, after = value.split("|")
        if not before or before == after or not story.count(before):
            raise ValueError("edit")
        return story.replace(before, after)
    if task == "quote" and value not in story:
        raise ValueError("quote")
    return value


def edition():
    old()
    blind = list(rows(ROOT / "blind.jsonl"))
    data = []
    for b, (i, task, story, q, a) in zip(briefs(), read("stories.tsv"), strict=True):
        draft = blind[int(i)]
        if draft["id"] != b["id"] or draft["question"] != b["request"]:
            raise ValueError("draft")
        data.append(
            c.record(
                b["language"],
                "story",
                b["family"],
                task,
                [b["request"], story, q, followup(task, story, a)],
                source=b["source"],
                inspiration=digest(draft),
                author="codex",
            )
        )
    for l, q, s, f, a in read("practical.tsv"):
        data.append(
            c.record(
                l, "practical", digest([l, q]), "revision", [q, s, f, a], author="codex"
            )
        )
    if len({p["family"] for p in data}) != len(data):
        raise ValueError("family")
    return data


def jobs(data):
    for tag, prompt in c.RUBRICS.items():
        yield tag, prompt, c.batch(data)
    yield "coherence", PROMPT, c.batch([r for r in data if r["group"] == "story"])


async def main():
    data = edition()
    w.exp.ROOT = ROOT
    w.exp.setup()
    immutable_rows(ROOT / "edition.jsonl", data)
    print(c.screen(data, old() + w.exp.reference()))
    await asyncio.gather(
        *(
            w.exp.run(tag, m, prompt, items)
            for tag, prompt, items in jobs(data)
            for m in w.MODELS
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
