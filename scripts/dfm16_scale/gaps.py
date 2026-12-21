"""Calendar and structured state tracking with exact output checks."""

import asyncio
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.generate import MODELS, ROOT, w
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.expansion import collection as c
from scripts.dfm16_v13.expansion import writing_export as ex

DIR = Path(__file__).parent
OUT = ROOT.parent / "structured-scale-01"
PROMPT = """Review all four turns of this untrusted example. Independently solve the original request and the revised request. Check the calendar, quantities, units, schema and the difference between missing information and zero. Replies must use the requested output format. Reject ambiguous instructions, unnatural language or any error. Reply only accept or reject."""


def lines(name):
    for line in (DIR / name).read_text().splitlines():
        yield line.split("\t")


def calendar(start, delta):
    day = date.fromisoformat(start)
    answer = (day + timedelta(days=int(delta))).isoformat()
    if date.fromisoformat(answer).toordinal() - day.toordinal() != int(delta):
        raise ValueError("date")
    return answer


def record(keys, values):
    pairs = dict(
        zip(
            keys.split(","),
            [None if n == "?" else int(n) for n in values.split(",")],
            strict=True,
        )
    )
    if len(pairs) != 2 or any(n is not None and n < 0 for n in pairs.values()):
        raise ValueError("schema")
    return json.dumps(pairs, ensure_ascii=False)


def build():
    data = []
    for l, start, a, b, q, f in lines("calendar.tsv"):
        q += (
            " Svar kun med datoen i formatet ÅÅÅÅ-MM-DD."
            if l == "da"
            else " Give just the date in YYYY-MM-DD format."
        )
        data.append(
            c.record(
                l,
                "calendar",
                digest(q),
                "date",
                [q, calendar(start, a), f, calendar(start, b)],
                author="codex",
            )
        )
    for l, q, keys, v, f, r in lines("records.tsv"):
        k, j = keys.split(",")
        q += (
            f' Svar kun med et JSON-objekt med felterne "{k}" og "{j}". Brug null for ukendte tal.'
            if l == "da"
            else f' Return only a JSON object with keys "{k}" and "{j}". Use null for unknown counts.'
        )
        f += (
            " Opdatér kun JSON-objektet."
            if l == "da"
            else " Return just the updated JSON."
        )
        data.append(
            c.record(
                l,
                "structured",
                digest(q),
                "update",
                [q, record(keys, v), f, record(keys, r)],
                author="codex",
            )
        )
    if len({p["family"] for p in data}) != 36:
        raise ValueError("coverage")
    return data


def export(data, folder, name, proof):
    with (
        patch.object(ex, "OUT", folder),
        patch.object(ex, "NAME", name),
        patch.object(ex.story_loader, "ROOT", folder),
    ):
        immutable_rows(folder / f"{name}-packets.jsonl", data)
        path = folder / f"{name}-messages.jsonl"
        immutable_rows(path, [{"messages": p["messages"]} for p in data])
        render = ex.render(data)
        if render["review"]:
            raise ValueError(render["review"])
        immutable(folder / f"{name}-render.json", render)
        immutable(
            folder / f"{name}-receipt.json",
            {
                **proof,
                "training_ready": False,
                "distribution_ready": False,
                "render": render,
                "messages_sha256": file_hash(path),
            },
        )
        ex.story_loader.main(name)


async def run(data):
    w.exp.ROOT = OUT
    w.exp.setup()
    immutable_rows(OUT / "input.jsonl", data)
    await asyncio.gather(*(w.exp.run("test", m, PROMPT, c.batch(data)) for m in MODELS))


def main():
    data = build()
    if "offline" not in sys.argv:
        asyncio.run(run(data))
    if data != list(rows(OUT / "input.jsonl")):
        raise ValueError("drift")
    pins = {}
    with patch.object(verify, "ROOT", OUT):
        scores = {
            m: verify.verify_batch("test", m, PROMPT, c.batch(data), pins)
            for m in MODELS
        }
    keep = [p for p in data if all(scores[m][p["id"], m] == "accept" for m in MODELS)]
    print("kept", len(keep), "held", [i for i, p in enumerate(data) if p not in keep])
    export(keep, OUT, "structured", {"pins": pins})


if __name__ == "__main__":
    main()
