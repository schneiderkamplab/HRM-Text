"""Resumable streaming review of all distinct assignments in the bounded pool."""

import asyncio
import fcntl
import json
import time
from collections import Counter

import httpx

from scripts.dfm16_v12.bind import Q, judge, requests, rows

journal = Q / "assignment-reviews.jsonl"


def jobs():
    done = {}
    if journal.exists():
        for s, m, i, h, v in rows(journal):
            key = (tuple(s), m, i)
            if key in done:
                raise ValueError("duplicate vote")
            done[key] = h
    with (Q / "bindings.jsonl").open() as f:
        while True:
            pos = f.tell()
            line = f.readline()
            if not line.endswith("\n"):
                f.seek(pos)
                if (Q / "bindings.json").exists():
                    if f.readline():
                        f.seek(pos)
                        continue
                    break
                time.sleep(1)
                continue
            r = json.loads(line)
            for key, req in requests([(r[:3], r[8], r[9])]):
                s, m, i, h = key
                old = done.pop((tuple(s), m, i), None)
                if old is None:
                    yield key, req
                elif old != h:
                    raise ValueError("changed request")
    if done:
        raise ValueError("stale votes")


async def decide(transport, req):
    for _ in range(2):
        try:
            return judge.verdict(await transport.post(req))["decision"]
        except httpx.HTTPError as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            if status in (401, 403, 404):
                raise
            vote = "transport_error"
        except (KeyError, ValueError, TypeError, IndexError):
            vote = "invalid"
    return vote


async def run():
    source = judge.Offload("read")
    disk = judge.Offload("journal")
    cpu = judge.Offload("encode")
    t = judge.Transport(judge.URL, 40, cpu, timeout=90)
    stream = jobs()
    failures = Counter()

    async def worker():
        while item := await source.call(next, stream, None):
            key, req = item
            vote = await decide(t, req)
            model = key[1]
            failures[model] = failures[model] + 1 if vote == "transport_error" else 0
            if vote == "transport_error":
                print(
                    "unresolved transport", model, key[-1], failures[model], flush=True
                )
            await disk.call(out.write, json.dumps(key + [vote]) + "\n")

            if failures[model] >= 40:
                raise RuntimeError(f"Arbiter unavailable for {model}")

    with journal.open("a", buffering=1) as out:
        fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
        tasks = [asyncio.create_task(worker()) for _ in range(40)]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await t.client.aclose()
            for service in (source, cpu, disk):
                service.close()


if __name__ == "__main__":
    asyncio.run(run())
