import asyncio
import json

import httpx
import pytest

from scripts.dfm16_v12 import quality_streams as streams


def test_pending_is_per_model_and_pinned(tmp_path, monkeypatch):
    monkeypatch.setattr(streams, "Q", tmp_path)
    monkeypatch.setattr(streams, "EXPECTED", 2)
    data = [[1, 2, i, None, None, None, None, None, [], []] for i in range(2)]
    (tmp_path / "bindings.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in data)
    )
    first, second = streams.judge.MODELS
    initial = list(streams.pending(first, {}))
    k = initial[0][0]
    assert list(streams.pending(first, {tuple(k[0]): k[-1]})) == initial[1:]
    with pytest.raises(ValueError, match="changed request"):
        list(streams.pending(second, {tuple(k[0]): k[-1]}))
    with pytest.raises(ValueError, match="coverage"):
        list(streams.pending(first, {(2, 2, 2): "extra"}))


def test_unavailable_writer_does_not_consume_other_queue(monkeypatch):
    async def scenario():
        failed, other = streams.judge.MODELS
        called = []
        outage = asyncio.Event()
        restore = asyncio.Event()

        class Client:
            def __init__(self, *args, **kwargs):
                self.client = self

            async def aclose(self):
                pass

            async def post(self, req):
                model = req["model"]
                if model == failed and not restore.is_set():
                    raise httpx.ConnectError("unavailable")
                called.append((model, req.get("row")))
                return {
                    "choices": [
                        {"finish_reason": "stop", "message": {"content": "accept"}}
                    ]
                }

        async def wait(_):
            outage.set()
            await restore.wait()

        monkeypatch.setattr(streams.judge, "Transport", Client)
        monkeypatch.setattr(streams.asyncio, "sleep", wait)
        paused = streams.Service(failed, None)
        live = streams.Service(other, None)
        pending = asyncio.create_task(paused.vote({"model": failed, "row": 1}))
        await asyncio.wait_for(outage.wait(), 1)
        assert await live.vote({"model": other, "row": 2}) == "accept"
        assert not pending.done()
        restore.set()
        assert await pending == "accept"
        assert [x for x in called if x[1]] == [(other, 2), (failed, 1)]

    asyncio.run(scenario())


def test_retry_limit():
    class Invalid:
        attempts = 0

        async def post(self, req):
            self.attempts += 1
            return {"choices": []}

    service = streams.Service(streams.judge.MODELS[0], None)
    service.transport = Invalid()
    assert asyncio.run(service.vote({})) == "invalid"
    assert service.transport.attempts == 2
