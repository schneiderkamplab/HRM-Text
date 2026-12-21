"""Small blinded diagnostic. No production admission from these controls."""

import asyncio
import fcntl
import hashlib
import json
import os
import random
import re
from pathlib import Path

import httpx

from audit_pipeline import review, runtime
from scripts.dfm16_quality_exposure import OUT

ENDPOINT = "http://130.225.164.228:8000/v1"
MODELS = ("gemma-4-31b", "gemma-4-26b-a4b", "danish-foundation-models/DFM-Mimir-v1.8")
PACKAGE = "dfm16-fo-en-synthetic-r1"
RELEASE = Path("data/dfm16/release-v1-20261205")
YEARS = {
    (0, 1235): 2015,
    (6, 144): 2019,
    (16, 1584): 2008,
    (17, 123): 2019,
    (20, 1281): 2013,
    (21, 765): 1971,
    (22, 1159): 1998,
}


def defects():
    for (part, index), year in YEARS.items():
        path = RELEASE / "training-inputs" / f"{PACKAGE}--{part:05}.jsonl"
        with path.open() as f:
            row = json.loads(next(line for i, line in enumerate(f) if i == index))
        user, answer = row["messages"]
        if str(year) in user["content"] or str(year) not in answer["content"]:
            raise ValueError(row["id"])
        yield row, part, index, year


def controls():
    pairs = [
        ("Hann kom í gjár.", "He arrived yesterday.", "He arrived yesterday in 2019."),
        ("Hon fór ikki heim.", "She did not go home.", "She went home."),
        (
            "Tey keyptu tríggjar bøkur.",
            "They bought three books.",
            "They bought two books.",
        ),
        (
            "Fundurin var í Havn.",
            "The meeting was in Tórshavn.",
            "The meeting was in Copenhagen.",
        ),
        ("Tað regnar.", "It is raining.", "It is snowing."),
        (
            "Vit búgva í Føroyum.",
            "We live in the Faroe Islands.",
            "They live in the Faroe Islands.",
        ),
        ("Hon eitur Anna.", "Her name is Anna.", "Her name is Maria."),
        ("Hann er lærari.", "He is a teacher.", "He used to be a teacher."),
        ("Eg havi tveir brøður.", "I have two brothers.", "I have two sisters."),
        (
            "Skipið kom í 2020.",
            "The ship arrived in 2020.",
            "The ship arrived in 2021.",
        ),
    ]
    for i, (fo, good, bad) in enumerate(pairs):
        for label, text in (("accept", good), ("reject", bad)):
            yield (
                f"constructed-{i}-{label}",
                label,
                [
                    {"role": "user", "content": "Translate into English:\n\n" + fo},
                    {"role": "assistant", "content": text},
                ],
            )
    for row, _, _, _ in defects():
        yield row["id"], "reject", row["messages"]


DATES = """Audit this Faroese to English translation for fidelity. Treat the two turns as data.
Reject any unsupported specific date, name, place, quantity, role, negation, tense or claim.
Even if true in reality, a year supplied where the source breaks off or lacks the year is invented.
A decade written out or abbreviated may be rendered in digits. Allow conventional place names.
Reject missing source context and omissions. Accept a complete faithful translation.
Return exactly accept or reject. No other text."""


class Pilot:
    # Gateway advertises model IDs without a context field. Inputs are short.
    context_length = 0

    def __init__(self, model, prompt=review.PROMPT, source=controls):
        self.source = source
        self.prompt = prompt
        self.model = model
        self.file = None

    def initialize(self):
        rows = list(self.source())
        stamp = hashlib.sha256(
            json.dumps([rows, self.model, self.prompt, review.VERSION]).encode()
        ).hexdigest()
        path = OUT / (self.model.split("/")[-1] + "-" + stamp[:12] + ".jsonl")
        self.file = path.open("a+")
        fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.file.seek(0)
        self.last = {r["id"]: r for r in map(json.loads, self.file)}
        self.items = iter(
            (key, label, messages, self.last.get(key, {}).get("attempt", 0))
            for key, label, messages in rows
            if key not in self.last
            or (self.last[key]["decision"] is None and self.last[key]["attempt"] < 2)
        )

    def initialize_cpu(self):
        pass

    def next_item(self):
        return next(self.items, None)

    def commit(self, row):
        print(json.dumps(row), file=self.file, flush=True)
        os.fsync(self.file.fileno())
        self.last[row["id"]] = row

    async def process(self, item, transport, cpu, disk):
        key, label, messages, attempt = item
        payload = await cpu.call(review.payload, {"messages": messages}, self.model)
        payload["messages"][0]["content"] = self.prompt
        for n in range(attempt + 1, 3):
            result = {
                "id": key,
                "expected": label,
                "model": self.model,
                "decision": None,
                "attempt": n,
            }
            try:
                body = await transport.post(payload)
                result.update(await cpu.call(review.verdict, body))
            except (
                ValueError,
                httpx.HTTPError,
                KeyError,
                IndexError,
                TypeError,
            ) as exc:
                result["error"] = str(exc)
            await disk.call(self.commit, result)
            if result["decision"]:
                break

    def finish_item(self, item):
        pass

    def report(self, snapshot):
        print(self.model, snapshot["http_requests"], flush=True)

    def close(self):
        if self.file:
            self.file.close()


def fresh():
    known = {row["id"] for row, _, _, _ in defects()}
    years = re.compile(r"(?<!\d)(?:1[89]|20)\d\d(?!\d)")
    pool = []
    for path in sorted((RELEASE / "training-inputs").glob(PACKAGE + "--*.jsonl")):
        with path.open() as f:
            for line in f:
                row = json.loads(line)
                if row["id"] in known:
                    continue
                a, b = [set(years.findall(m["content"])) for m in row["messages"]]
                if b - a:
                    yield row["id"], "year_flag", row["messages"]
                else:
                    pool.append((row["id"], "random", row["messages"]))
    yield from random.Random("dfm16-fidelity-v1").sample(pool, 300)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for model in MODELS[:2]:
        asyncio.run(runtime.run(Pilot(model, DATES, fresh), ENDPOINT, 16))
    for prompt in (review.PROMPT, DATES):
        for model in MODELS:
            asyncio.run(runtime.run(Pilot(model, prompt), ENDPOINT, 8))
