"""Feed each model continuously across independent screen journals."""

import asyncio
import os
import threading
from collections import Counter
from functools import wraps

from audit_pipeline import runtime
from scripts.dfm16_quota import screen as s
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.experiment import MODELS, judges

LOCK = threading.Lock()


def serialized(f):
    @wraps(f)
    def locked(*args):
        with LOCK:
            return f(*args)

    return locked


def work():
    decks = {lang: s.read(s.ROOT / f"{lang}.jsonl") for lang in ("da", "en")}
    for start in range(0, max(map(len, decks.values())), 256):
        for lang, deck in decks.items():
            batch = deck[start : start + 256]
            if not batch:
                continue
            folder = s.ROOT / f"{start:05}-{lang}"
            for axis, items, prompt in s.jobs(folder, batch, lang):
                if axis == s.ROOT / "00000-da/idiom":
                    continue
                yield axis, items, prompt


class Rolling:
    context_length = 0

    def __init__(self, model):
        self.model = model
        self.pending = Counter()
        self.current = None
        self.active = {}

    def initialize(self):
        self.axes = iter(work())

    def initialize_cpu(self):
        pass

    @serialized
    def open(self, axis, items, prompt):
        if (axis / "votes.jsonl").exists():
            return None
        judges.OUT = axis / "journal"
        judges.OUT.mkdir(exist_ok=True, parents=True)
        a = judges.Pilot(self.model, prompt, lambda: items)
        try:
            a.initialize()
        except BlockingIOError:
            a.close()
            return None
        self.active[a] = axis, items
        return a

    def next_item(self):
        while True:
            if self.current is None:
                job = next(self.axes, None)
                if job is None:
                    return None
                self.current = self.open(*job)
                if self.current is None:
                    continue
            a = self.current
            item = a.next_item()
            if item is not None:
                self.pending[a] += 1
                return a, item
            self.current = None
            self.complete(a)

    @serialized
    def complete(self, a):
        if self.pending[a] or a is self.current:
            return
        axis, items = self.active.pop(a)
        immutable_rows(
            axis / f"vote-{self.model}.jsonl", [a.last[k] for k, _, _ in items]
        )
        a.close()
        del self.pending[a]
        if (
            all((axis / f"vote-{m}.jsonl").exists() for m in MODELS)
            and not (axis / "votes.jsonl").exists()
        ):
            verify.ROOT = axis
            pins = {}
            votes = [
                verify.verify_batch("vote", m, a.prompt, items, pins) for m in MODELS
            ]
            immutable(axis / "pins.json", pins)
            s.write(
                axis / "votes.jsonl",
                [
                    {
                        "id": k,
                        "votes": [v[k, m] for v, m in zip(votes, MODELS, strict=True)],
                    }
                    for k, _, _ in items
                ],
            )
            print("verified", axis, flush=True)

    async def process(self, item, transport, cpu, disk):
        a, row = item
        await a.process(row, transport, cpu, disk)

    def finish_item(self, item):
        a, _ = item
        self.pending[a] -= 1
        self.complete(a)

    def report(self, snapshot):
        print(
            self.model,
            snapshot["http_requests"],
            snapshot["http_errors"],
            snapshot["http_inflight"],
            flush=True,
        )

    def close(self):
        for a in self.active:
            a.close()


async def main():
    s.verify()
    data = s.untouched()
    for lang in ("da", "en"):
        if s.read(s.ROOT / f"{lang}.jsonl") != s.ordered(data, lang):
            raise ValueError("deck")
    concurrency = int(os.getenv("DFM16_ROLLING_CONCURRENCY", "48"))
    if concurrency < 1:
        raise ValueError("concurrency")
    await asyncio.gather(
        *(runtime.run(Rolling(m), judges.ENDPOINT, concurrency, signals=False) for m in MODELS)
    )


if __name__ == "__main__":
    asyncio.run(main())
