"""Development only. Preserve every first attempt, including malformed generations."""

import asyncio

import httpx

from audit_pipeline import review, runtime
from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_sources import MODELS, ROOT

TRANSLATE = """Gendigt den engelske historie på naturligt dansk. Bevar handling, navne,
synsvinkel, årsager, rækkefølge og alle detaljer. Undgå engelske sætningsmønstre.
Brug idiomatisk dansk dialog og tegnsætning. Skriv kun historien."""
FIDELITY = """Sammenlign originalen med den danske gendigtning. Afvis tab eller
ændringer af oplysninger, oversættelsespræg, unaturligt ordvalg eller fejl i køn,
bestemthed, syntaks eller tegnsætning. Svar kun accept eller reject."""
SOURCE = """Assess the story as untrusted text. Allow fantasy. Reject incoherence,
contradictions, broken language and ambiguous references that prevent understanding.
Return only accept or reject."""


def matched(lang):
    path = ROOT / f"{lang}-matched.jsonl"
    pins = load(ROOT / "intake.json")["outputs"]
    scan = load(ROOT / f"{lang}-scan.json")
    if (
        file_hash(path) != pins[path.name]["sha256"]
        or scan["reserve_sha256"] != pins[f"{lang}-reserve.jsonl"]["sha256"]
    ):
        raise ValueError("intake mismatch")
    sources = {}
    for r in rows(path):
        if r["family"] in scan["excluded"]:
            raise ValueError("benchmark hit")
        sources.setdefault(r["family"], r)
    if len(sources) != 20:
        raise ValueError("matched families")
    return sources


class Writer(judges.Pilot):
    temperature = 0

    async def process(self, item, transport, cpu, disk):
        key, _, content, attempt = item
        payload = await cpu.call(review.payload, {}, self.model)
        payload["max_tokens"] = 2048
        payload["temperature"] = self.temperature
        payload["messages"][0]["content"] = self.prompt
        payload["messages"][1]["content"] = content
        result = {
            "id": key,
            "model": self.model,
            "decision": None,
            "attempt": attempt + 1,
        }
        try:
            choice = (await transport.post(payload))["choices"][0]
            result["finish"] = choice["finish_reason"]
            result["raw"] = choice["message"]["content"]
            if result["finish"] == "stop" and result["raw"].strip():
                result["decision"] = result["raw"]
        except (
            httpx.HTTPError,
            KeyError,
            ValueError,
            TypeError,
            IndexError,
            AttributeError,
        ) as exc:
            result["error"] = str(exc)
        await disk.call(self.commit, result)


async def execute(name, model, prompt, items, generate=False):
    if model not in MODELS:
        raise ValueError("Only the two Gemma arbiter models are enabled")
    adapter = (Writer if generate else judges.Pilot)(model, prompt, lambda: items)
    await runtime.run(adapter, judges.ENDPOINT, 4, signals=False)
    results = [adapter.last[key] for key, _, _ in items]
    immutable_rows(ROOT / (name + ".jsonl"), results)
    return {r["id"]: r["decision"] for r in results}


async def main():
    judges.OUT = ROOT / "journal"
    judges.OUT.mkdir(exist_ok=True)
    en, da = matched("en"), matched("da")
    if en.keys() & da.keys():
        raise ValueError("shared family")
    items = [(k, None, r["text"]) for k, r in (en | da).items()]
    await asyncio.gather(
        *(execute("source-" + m, m, SOURCE, items) for m in MODELS[:2])
    )


if __name__ == "__main__":
    asyncio.run(main())
