"""Generate replacement prompts separately from the immutable training corpus."""

import asyncio
import json
import re

import httpx

from audit_pipeline import review, runtime
from scripts.dfm16_pairs.index import ROOT
from scripts.dfm16_pairs.review import PROMPT, conversations, packet
from scripts.dfm16_quality_judges import ENDPOINT, MODELS, Pilot

FIX = """Edit only the supplied Norwegian Nynorsk user prompt. Return only the corrected prompt, in idiomatic Nynorsk. Remove the private-use placeholder and ask for the final numeric answer in LaTeX boxed notation in words. Preserve all facts, numbers and constraints including whether steps are wanted. Do not solve it or add headings."""


def cases():
    for r in conversations():
        if r["language"] == "nn" and "placeholder" in r["flags"]:
            yield r


def inputs():
    for r in cases():
        yield r["id"], "nn", r["messages"][0]["content"]


def parse(body, original):
    choice = body["choices"][0]
    value = choice["message"]["content"].strip()
    if (
        choice["finish_reason"] != "stop"
        or re.findall(r"\d+", value) != re.findall(r"\d+", original)
        or re.search("[\ue000-\uf8ff]", value)
    ):
        raise ValueError("invalid rewrite")
    return value


class Editor(Pilot):
    async def process(self, item, transport, cpu, disk):
        key, _, original, attempt = item
        payload = await cpu.call(review.payload, {}, self.model)
        payload["max_tokens"] = 512
        payload["messages"][0]["content"] = self.prompt
        payload["messages"][1]["content"] = original
        for n in range(attempt + 1, 3):
            result = {"id": key, "model": self.model, "decision": None, "attempt": n}
            try:
                result["decision"] = await cpu.call(
                    parse, await transport.post(payload), original
                )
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


def main():
    editor = Editor(MODELS[0], FIX, inputs)
    asyncio.run(runtime.run(editor, ENDPOINT, 2))

    def checks():
        for r in cases():
            p = packet(r)
            p["messages"][0]["content"] = editor.last[r["id"]]["decision"]
            if not p["messages"][0]["content"]:
                raise ValueError(r["id"])
            yield r["id"], "nn", p

    judge = Pilot(MODELS[1], PROMPT, checks)
    asyncio.run(runtime.run(judge, ENDPOINT, 2))
    with (ROOT / "repair-proposals.jsonl").open("w") as f:
        for key, _, p in checks():
            print(
                json.dumps(
                    {
                        "id": key,
                        "messages": p["messages"],
                        "generation": editor.last[key],
                        "review": judge.last[key],
                        "included": False,
                    },
                    ensure_ascii=False,
                ),
                file=f,
            )


if __name__ == "__main__":
    main()
