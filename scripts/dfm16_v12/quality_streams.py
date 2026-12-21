"""One rolling review queue per Gemma, with model-specific outage recovery."""

import asyncio
import fcntl
import json

import httpx

from audit_pipeline.runtime import EndpointUnavailable
from scripts.dfm16_v12.quality import Q, judge, requests

JOURNAL = Q / "reviews.jsonl"
EXPECTED = 246990
CONCURRENCY = 20


def snapshot():
    done = {m: {} for m in judge.MODELS}
    with JOURNAL.open() as stream:
        for line in stream:
            s, m, kind, h, v = json.loads(line)
            if (
                kind != "quality"
                or tuple(s) in done[m]
                or v not in ("accept", "reject", "invalid", "transport_error")
            ):
                raise ValueError("invalid journal")
            done[m][tuple(s)] = h
    return done


def pending(model, done):
    count = 0
    with (Q / "bindings.jsonl").open() as stream:
        for line in stream:
            r = json.loads(line)
            key, req = next(
                (k, q) for k, q in requests([(r[:3], r[8], r[9])]) if k[1] == model
            )
            count += 1
            previous = done.pop(tuple(key[0]), None)
            if previous is None:
                yield key, req
            elif previous != key[3]:
                raise ValueError("changed request")
    if done or count != EXPECTED:
        raise ValueError("coverage")


class Service:
    def __init__(self, model, cpu):
        self.model = model
        self.cpu = cpu
        self.transport = None
        self.lock = asyncio.Lock()
        self.clients = []

    async def ready(self):
        async with self.lock:
            if self.transport is not None:
                return self.transport
            probe = judge.payload({}, self.model)
            probe["messages"] = [{"role": "user", "content": "Reply with accept."}]
            while True:
                client = judge.Transport(judge.URL, CONCURRENCY, self.cpu, timeout=90)
                try:
                    result = await client.post(probe)
                    if judge.verdict(result)["decision"] != "accept":
                        raise ValueError("probe failed")
                except (
                    httpx.HTTPError,
                    EndpointUnavailable,
                    ValueError,
                    KeyError,
                    IndexError,
                    TypeError,
                ) as exc:
                    await client.client.aclose()
                    if getattr(getattr(exc, "response", None), "status_code", None) in (
                        401,
                        403,
                        404,
                    ):
                        raise
                    print(
                        self.model,
                        "waiting for inference",
                        type(exc).__name__,
                        flush=True,
                    )
                    await asyncio.sleep(60)
                    continue
                self.transport = client
                self.clients.append(client)
                print(self.model, "inference verified", flush=True)
                return client

    async def vote(self, req):
        for _ in range(2):
            t = await self.ready()
            try:
                return judge.verdict(await t.post(req))["decision"]
            except (httpx.HTTPError, EndpointUnavailable) as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status in (401, 403, 404):
                    raise
                if self.transport is t and (
                    status is None or status >= 500 or status == 429
                ):
                    self.transport = None
                vote = "transport_error"
            except (ValueError, KeyError, IndexError, TypeError):
                vote = "invalid"
        return vote


async def run_model(model, done, disk, out):
    cpu = judge.Offload("encode-" + model)
    source = judge.Offload("input-" + model)
    service = Service(model, cpu)
    stream = pending(model, done)
    count = len(done)
    print(model, "journal", count, flush=True)

    async def worker():
        nonlocal count
        while item := await source.call(next, stream, None):
            k, req = item
            vote = await service.vote(req)
            await disk.call(out.write, json.dumps(k + [vote]) + "\n")
            count += 1
            if count % 1000 == 0 or vote == "transport_error":
                print(model, count, vote, flush=True)

    try:
        async with asyncio.TaskGroup() as group:
            for _ in range(CONCURRENCY):
                group.create_task(worker())
        if count != EXPECTED:
            raise ValueError("incomplete")
        print(model, "done", count, flush=True)
    finally:
        for client in service.clients:
            await client.client.aclose()
        cpu.close()
        source.close()


async def main():
    disk = judge.Offload("journal")
    try:
        with JOURNAL.open("a", buffering=1) as out:
            fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
            done = await disk.call(snapshot)
            async with asyncio.TaskGroup() as group:
                for m in judge.MODELS:
                    group.create_task(run_model(m, done[m], disk, out))
    finally:
        disk.close()


if __name__ == "__main__":
    asyncio.run(main())
