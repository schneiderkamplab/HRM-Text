"""Bilingual editorial batch with source-linked follow-ups and practical revisions."""

import asyncio
import re
from collections import Counter, defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import CONTROL, grams
from scripts.dfm16_v12.story_sources import normalized
from scripts.dfm16_v13.expansion.writers import (
    DIR,
    MODELS,
    OUT,
    ROOT,
    blind,
    briefs,
    exp,
)
from scripts.dfm16_v13.stories.review import PROMPTS, visible

RUBRICS = {
    "language": PROMPTS["copy"],
    "meaning": """Assess this untrusted conversation for training. Check both assistant turns against the reader's requests. Reject any incorrect inference, unsupported fact presented as evidence, missing instruction, implausible plot, missing answer, altered number or date that should be preserved, or gratuitous revision. Allow invented details in fiction and accept justified uncertainty about information missing from the text. Return only accept or reject.""",
}


def record(lang, group, family, task, turns, **metadata):
    if len(turns) != 4 or any(not t.strip() or CONTROL.search(t) for t in turns):
        raise ValueError("turns")
    return {
        "id": digest([family, turns]),
        "language": lang,
        "group": group,
        "family": family,
        "task": task,
        "split": "train-candidate",
        "messages": [
            {"role": role, "content": v}
            for role, v in zip(["user", "assistant"] * 2, turns, strict=True)
        ],
        **metadata,
    }


def revise(text, before, after):
    if not before or text.count(before) != 1 or before == after:
        raise ValueError("ambiguous revision")
    return text.replace(before, after)


def practical():
    for line in (DIR / "practical.tsv").read_text().splitlines():
        lang, form, q, a, q2, old, new, required = line.replace("~", "\n").split("\t")
        b = new if old == "*" else revise(a, old, new)
        if any(f not in a or f not in b for f in required.split("|")):
            raise ValueError(form)
        if set(re.findall(r"\d+", b)) - set(re.findall(r"\d+", q + q2 + a)) and (
            lang,
            form,
        ) not in {("en", "handover"), ("da", "handover")}:
            raise ValueError("new number")
        if (
            form == "handover"
            and ("20 tickets" if lang == "en" else "Kun 1 af dem") not in b
        ):
            raise ValueError("count")
        if form == "sign" and max(len(words(t)) for t in (a, b)) > (
            7 if lang == "en" else 10
        ):
            raise ValueError("sign")
        if form == "reminder" and lang == "da" and len(words(b)) >= 25:
            raise ValueError("sms")
        if (
            lang == "en"
            and form == "checklist"
            and b.splitlines() != [a.splitlines()[i] for i in [1, 0, 2]]
        ):
            raise ValueError("order")
        yield record(
            lang,
            "practical",
            digest(["original", lang, q]),
            form,
            [q, a, q2, b],
            source="original-editorial",
            author="codex",
            invariants=required.split("|"),
        )


def stories():
    data = briefs()
    draw = blind(data)
    if (
        list(rows(OUT / "briefs.jsonl")) != data
        or list(rows(OUT / "blind.jsonl")) != draw
        or file_hash(OUT / "blind.jsonl")
        != "758706294234eb59bd113b655461edb3cd8d78fc3895692e7b47710950ff5a3d"
    ):
        raise ValueError("draw")
    source = {p["id"]: p for p in data}
    for l in ("da", "en"):
        for edit in rows(DIR / f"{l}.jsonl"):
            k = edit["id"]
            r = source.pop(k)
            selected = draw[edit["idx"]]
            if selected["id"] != k or r["language"] != l or not edit["why"]:
                raise ValueError("editorial identity")
            task = edit["kind"]
            if task == "hold":
                continue
            text = edit["text"]
            answer = edit["t"]
            if task == "edit":
                answer = revise(text, answer, edit["b"])
            elif task == "quote":
                if text.count(answer) != 1:
                    raise ValueError("evidence")
            elif task == "summary":
                limit = {"en-05": 19, "en-10": 15, "da-04": 20, "da-08": 15}[k]
                if len(words(answer)) > limit:
                    raise ValueError("summary")
            elif task not in ("unknown", "correct", "paraphrase"):
                raise ValueError(task)
            if grams(text, 7) & grams(r["seed"], 7):
                raise ValueError("copied")
            yield record(
                l,
                "story",
                r["family"],
                task,
                [r["request"], text, edit["q"], answer],
                source=r["source"],
                form=r["form"],
                author="codex",
                draft=digest(selected),
                note=edit["why"],
            )
    if source:
        raise ValueError("coverage")


def screen(data, previous):
    index = defaultdict(set)
    flags = defaultdict(set)
    for p in previous + data:
        k = p["id"]
        index["family", p["family"]].add(k)
        index["request", normalized(p["messages"][0]["content"])].add(k)
        for t in p["messages"][1::2]:
            index["exact", normalized(t["content"])].add(k)
        for phrase in grams(p["messages"][1]["content"], 5):
            index["phrase", phrase].add(k)
    for (reason, _), ids in index.items():
        if len(ids) > 1:
            for k in ids:
                flags[k].add(reason)
    return {p["id"]: sorted(flags[p["id"]]) for p in data if flags[p["id"]]}


def build():
    data = list(stories()) + list(practical())
    if Counter((p["language"], p["group"]) for p in data) != {
        ("da", "story"): 11,
        ("en", "story"): 12,
        ("da", "practical"): 12,
        ("en", "practical"): 12,
    }:
        raise ValueError("inventory")
    if len({p["id"] for p in data}) != len(data):
        raise ValueError("identity")
    path = ROOT / "stories-02/dialogues-01"
    if (
        file_hash(path / "candidates.jsonl")
        != load(path / "receipt.json")["pins"]["candidates.jsonl"]
    ):
        raise ValueError("parent")
    return data, screen(data, exp.reference() + list(rows(path / "candidates.jsonl")))


def batch(data):
    return [(p["id"], None, visible(p)) for p in data]


async def main():
    data, flags = build()
    print("screen", flags)
    exp.ROOT = OUT
    exp.setup()
    immutable_rows(OUT / "edition.jsonl", data)

    async def judge(m):
        for tag, prompt in RUBRICS.items():
            await exp.run(tag, m, prompt, batch(data))

    await asyncio.gather(*(judge(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
