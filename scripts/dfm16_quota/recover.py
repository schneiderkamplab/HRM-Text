"""Wait for both Gemma backends before resuming the journaled screen."""

import asyncio
import fcntl
import os
import time

import httpx

from audit_pipeline import review
from scripts.dfm16_quota import rolling as r


def healthy():
    try:
        resp = httpx.get(
            r.judges.ENDPOINT.removesuffix("/v1") + "/health",
            timeout=10,
            trust_env=False,
        )
        resp.raise_for_status()
        models = resp.json()["models"]
        return isinstance(models, dict) and all(models.get(m) is True for m in r.MODELS)
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        return False


async def probe(model):
    example = {
        "messages": [
            {"role": "user", "content": "Write the number three as a digit."},
            {"role": "assistant", "content": "3"},
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=180, trust_env=False) as client:
            response = await client.post(
                r.judges.ENDPOINT + "/chat/completions",
                json=review.payload(example, model),
            )
            response.raise_for_status()
            decision = review.verdict(response.json())["decision"]
            print(time.ctime(), model, "control", decision, flush=True)
            return decision == "accept"
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as error:
        print(time.ctime(), model, type(error).__name__, flush=True)
        return False


async def probes():
    return all(await asyncio.gather(*(probe(m) for m in r.MODELS)))


def main():
    os.environ.setdefault("DFM16_ROLLING_CONCURRENCY", "12")
    with (r.s.ROOT / ".recover.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while True:
            print(time.ctime(), "checking Gemma health", flush=True)
            while not healthy() and not asyncio.run(probes()):
                time.sleep(60)
            print(time.ctime(), "resuming saved journals", flush=True)
            try:
                asyncio.run(r.main())
                return
            except r.runtime.EndpointUnavailable:
                print(time.ctime(), "endpoint unavailable", flush=True)
                time.sleep(60)


if __name__ == "__main__":
    main()
