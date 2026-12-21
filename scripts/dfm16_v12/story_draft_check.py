"""Preserve first attempts and screen the entire development batch before manual inspection."""

import asyncio
from collections import Counter

from dfm12.io import rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_development import decode
from scripts.dfm16_v12.story_diversity import distribution, words
from scripts.dfm16_v12.story_editor import dialogue
from scripts.dfm16_v12.story_fresh import MODELS, NAME, NAMES, ROOT, WRITER, briefs
from scripts.dfm16_v12.story_gate import collision_index, validate
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_repair import append_once


def outputs(suffix, keys):
    records = list(rows(ROOT / (NAME + "-" + suffix + ".jsonl")))
    if [r["id"] for r in records] != keys or any(r["model"] != WRITER for r in records):
        raise ValueError("coverage")
    return {r["id"]: r["decision"] for r in records}


def extract(p, i, answer, changes):
    obj = decode(answer)
    task = p["task"]
    request, text = obj["user"], obj["answer"]
    if not isinstance(request, str) or not isinstance(text, str):
        raise TypeError("fields")
    p["source"] = ""
    edits = []
    if task in ("creative", "revision"):
        if len(text.split()) >= 140:
            raise ValueError("length")
        if set(words(text)) & {
            "leo",
            "pip",
            "lily",
            "maya",
            "elara",
            "barnaby",
            "silas",
            "rhythmic",
            "tapestry",
            "suddenly",
        }:
            raise ValueError("stock wording")
        if task == "revision":
            if NAMES[i // 5] not in request or NAMES[i // 5] not in text:
                raise ValueError("name")
            changes = decode(changes)["edits"]
            if len(changes) != 2 or changes[0]["new"] != changes[1]["old"]:
                raise ValueError("dependency")
            for c in changes:
                if c["old"] == text or c["new"] in text:
                    raise ValueError("revision")
                edits.append((c["user"], c["old"], c["new"]))
    else:
        p["source"] = p["text"]
        full = append_once(request, p["source"])
        p["removed_duplicate"] = full != request.rstrip() + "\n\n" + p["source"]
        request = full
        if task == "qa":
            p["evidence"] = obj["evidence"]
    p["messages"] = dialogue(request, text, edits)
    validate(p)


def assemble():
    data = list(briefs())
    if data != list(rows(ROOT / (NAME + "-sources.jsonl"))):
        raise ValueError("sources")
    first = outputs("first", [p["id"] for p in data])
    edits = outputs(
        "edits", [p["id"] for p in data if p["task"] == "revision" and first[p["id"]]]
    )
    for i, p in enumerate(data):
        try:
            extract(p, i, first[p["id"]], edits.get(p["id"]))
        except (ValueError, TypeError, AttributeError, KeyError, IndexError) as exc:
            p["hold"] = str(exc)
    return data


async def main():
    judges.OUT = ROOT / "journal"
    data = assemble()
    parsed = [p for p in data if "hold" not in p]
    flags = collision_index(parsed)
    for p in parsed:
        p["collisions"] = flags.get(p["id"], [])
    immutable_rows(ROOT / (NAME + "-packets.jsonl"), data)
    creative = [p for p in parsed if p["task"] in ("creative", "revision")]
    stats = {
        "training_ready": False,
        "parsed": len(parsed),
        "held": Counter(p["hold"] for p in data if "hold" in p),
        "collisions": flags,
        "removed_duplicate": sum(bool(p.get("removed_duplicate")) for p in data),
        "requests": distribution([p["messages"][0]["content"] for p in creative]),
        "answers": distribution([p["messages"][1]["content"] for p in creative]),
        "followups": distribution(
            [m["content"] for p in creative for m in p["messages"][2::2]]
        ),
    }
    immutable(ROOT / (NAME + "-structure.json"), stats)
    print(stats["parsed"], stats["held"], len(flags), flush=True)
    items = [
        (
            p["id"],
            None,
            {
                k: p.get(k)
                for k in ("language", "task", "source", "messages", "evidence")
            },
        )
        for p in parsed
    ]
    if items:
        await execute(NAME + "-by-" + MODELS[0], MODELS[0], RULES, items)


if __name__ == "__main__":
    asyncio.run(main())
