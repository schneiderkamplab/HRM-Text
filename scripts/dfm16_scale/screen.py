"""Consume complete generation journal records while writers continue running."""

import asyncio
import fcntl
import json
import re
import sys

from dfm12.io import digest, rows
from scripts.dfm16_growth.stress import PROMPT
from scripts.dfm16_scale.generate import MODELS, ROOT, runtime, w
from scripts.dfm16_v13.expansion import collection as c
from scripts.dfm16_v13.stories.review import PROMPTS

RUBRICS = {
    "language": PROMPTS["copy"]
    + " Check all four turns. Reject unnatural translated language, repetitive boilerplate, mixed languages, or instructions leaking into the sample. Both turns must use the indicated language, da means Danish and en means English.",
    "meaning": PROMPT
    + " Reject generic filler, a non-story, an unnatural follow-up, or a request that gives away the whole ending. Check whether each requested detail is present and every claim in the last turn follows from the story.",
}


def parse(p, r):
    raw = (r["decision"] or "").strip()
    if not raw or len(raw) > 4200 or r["model"] != p["author"]:
        return
    parts = [s.strip() for s in re.split(r"(?m)^[ \t]*###[ \t]*$", raw)]
    if len(parts) != 4:
        raw = re.sub(r"(?m)^[ \t]*###[ \t]*$", "", raw)
        parts = re.split(r"\n\s*\n", raw)
        if len(parts) != 4:
            return
    q, s, f, a = parts
    if not all(
        t.strip()
        and not c.CONTROL.search(t)
        and not re.search(
            r"(?im)^(?:\d[.)] |user:|assistant:|bruger:|assistent:|###)|<\||\|>|�", t
        )
        for t in parts
    ):
        return
    if not (
        4 <= len(q.split()) <= 75
        and 27 <= len(s.split()) <= 180
        and 2 <= len(f.split()) <= 55
        and len(a.split()) <= 185
    ):
        return
    if p["task"] == "quote" and a.strip('”"“»«') not in s:
        return
    if p["task"] == "edit":
        x, y = s.split(), a.split()
        if len(x) != len(y) or sum(i != j for i, j in zip(x, y)) != 1:
            return
    elif len(a.split()) > 62:
        return
    if len(set(parts)) != 4 or len(set(c.words(s))) / len(c.words(s) or [0]) < 0.44:
        return
    return c.record(
        p["language"],
        "story",
        p["family"],
        p["task"],
        parts,
        source=p["source"],
        author=p["author"],
        form=p["form"],
        seed_id=p["id"],
    )


def stream(seed):
    for path in sorted((ROOT / "journal").glob("*.jsonl")):
        with path.open() as f:
            for line in f:
                if not line.endswith("\n"):
                    break
                r = json.loads(line)
                if p := parse(seed[r["id"]], r):
                    yield p


def key(p, tag):
    return digest([p["id"], RUBRICS[tag]])


class Review(w.exp.judges.Pilot):
    def __init__(self, m, tag, seed):
        super().__init__(m, RUBRICS[tag])
        self.seed = seed
        self.tag = tag

    def initialize(self):
        path = ROOT / f"{self.tag}-{self.model}.jsonl"
        self.file = path.open("a+")
        fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.file.seek(0)
        self.last = {r["id"]: r for r in map(json.loads, self.file)}
        self.items = self.source_rows()

    def source_rows(self):
        seen = set()
        for p in stream(self.seed):
            k = key(p, self.tag)
            if k in seen:
                continue
            seen.add(k)
            r = self.last.get(k, {})
            if r.get("decision") is None and r.get("attempt", 0) < 2:
                yield k, None, c.visible(p), r.get("attempt", 0)

    def report(self, s):
        pass


async def main():
    seed = {p["id"]: p for p in rows(ROOT / "seeds.jsonl")}
    pending = set()
    sizes = {}
    while True:
        for tag in RUBRICS:
            for m in MODELS:
                name = (tag, m)
                if any(t.get_name() == str(name) for t in pending):
                    continue
                size = await asyncio.to_thread(
                    lambda: sum(
                        p.stat().st_size for p in (ROOT / "journal").glob("*.jsonl")
                    )
                )
                if sizes.get(name) == size:
                    continue
                sizes[name] = size
                a = Review(m, tag, seed)
                pending.add(
                    asyncio.create_task(
                        runtime.run(a, w.exp.judges.ENDPOINT, 18, signals=False),
                        name=str(name),
                    )
                )
        if not pending:
            if "once" in sys.argv or (ROOT / "finish").exists():
                break
            await asyncio.sleep(2)
            continue
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            t.result()


if __name__ == "__main__":
    asyncio.run(main())
