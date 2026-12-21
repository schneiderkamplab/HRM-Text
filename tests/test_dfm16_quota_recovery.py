import httpx
import pytest

from scripts.dfm16_quota import recover, view


@pytest.mark.parametrize(
    "states, expected",
    [
        ([True, True], True),
        ([True, False], False),
        ([False, False], False),
        (["false", True], False),
        ([], False),
    ],
)
def test_health_requires_two_available_models(states, expected, monkeypatch):
    def health(url, **kwargs):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"gateway": "healthy", "models": dict(zip(recover.r.MODELS, states))},
        )

    monkeypatch.setattr(recover.httpx, "get", health)
    assert recover.healthy() is expected


def test_repeated_ending():
    assert view.ending_warning("“Goodnight,” he WHISPERED.")
    assert not view.ending_warning("whispering " + "word " * 12)
    assert not view.ending_warning("The horse whisperer.")


@pytest.mark.parametrize(
    "answer,expected", [("accept", True), ("reject", False), ("yes", False)]
)
def test_control_needs_correct_plain_verdict(answer, expected, monkeypatch):
    async def fake(self, url, *, json):
        assert json["chat_template_kwargs"]["enable_thinking"] is False
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": answer}}]
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake)
    assert recover.asyncio.run(recover.probes()) is expected


def test_danish_suspicious_forms():
    assert view.danish_warnings("Det vande skvulpedede.") == [
        "det vande",
        "skvulpedede",
    ]
    assert (
        view.danish_warnings("Så så de de andre. Han kedede sig. Det vandede græs.")
        == []
    )


def test_receipt_queue_dispatch(tmp_path, monkeypatch):
    from scripts.dfm16_quota import commit_batch as q

    calls = []
    monkeypatch.setattr(q.edition, "BOOK", tmp_path)
    monkeypatch.setattr(q.edition, "main", calls.append)
    monkeypatch.setattr(q.linebatch, "register", lambda tag, stream: calls.append(tag))
    q.commit("patch30")
    q.commit("02048-en")
    assert calls == ["patch30", "02048-en"]
    (tmp_path / "00000.jsonl").write_text('{"folder":"patch30"}\n')
    with pytest.raises(ValueError, match="already registered"):
        q.commit("patch30")
    with pytest.raises(ValueError):
        q.commit("../patch30")
    assert len(calls) == 2
