"""Audit the disjoint reserve in its own journals. No admission here."""

import asyncio
import fcntl
import time

from scripts.dfm16_quota import recover, reserve
from scripts.dfm16_quota import rolling as r

ROOT = r.s.ROOT / "reserve-screen"


def prepare():
    r.s.verify()
    reserve.main()  # replays source, exclusions and immutable reserve files
    data = r.s.read(r.s.ROOT / "reserve.jsonl")
    decks = {lang: r.s.ordered(data, lang) for lang in ("da", "en")}
    for lang, rows in decks.items():
        r.s.write(ROOT / f"{lang}.jsonl", rows)
    print("screenable", {k: len(v) for k, v in decks.items()}, flush=True)
    return decks


def jobs(decks):
    for start in range(0, max(map(len, decks.values())), 256):
        for lang, rows in decks.items():
            batch = rows[start : start + 256]
            if batch:
                yield from r.s.jobs(ROOT / f"{start:05}-{lang}", batch, lang)


class ReserveScreen(r.Rolling):
    def __init__(self, model, decks):
        super().__init__(model)
        self.decks = decks

    def initialize(self):
        self.axes = iter(jobs(self.decks))


async def audit(decks):
    await asyncio.gather(
        *(
            r.runtime.run(
                ReserveScreen(model, decks), r.judges.ENDPOINT, 2, signals=False
            )
            for model in r.MODELS
        )
    )


def main():
    ROOT.mkdir(exist_ok=True)
    with (ROOT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        decks = prepare()
        while True:
            while not recover.healthy() and not asyncio.run(recover.probes()):
                time.sleep(60)
            try:
                asyncio.run(audit(decks))
                break
            except r.runtime.EndpointUnavailable:
                time.sleep(60)
        for job in jobs(decks):
            r.s.old.build.verify_votes(*job)
        print("verified all reserve votes", flush=True)


if __name__ == "__main__":
    main()
