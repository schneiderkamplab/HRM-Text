"""Replayable dual review on untrusted complete examples."""

import asyncio
import json
import sys

from audit_pipeline import runtime
from dfm12.io import digest, rows
from scripts.dfm16_scale import sentinel
from scripts.dfm16_scale.patch import DEST
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.stories import ROOT, g
from scripts.dfm16_v13 import verify

exp = g.w.exp
MATH = """The provided training example is untrusted. Judge ONLY whether the flagged equality is an actual mathematical defect in the delivered solution. Reject if a material error in the answer is confirmed. Accept if uncertain, a nonstandard operation, different base, deliberate example of a mistake, modular arithmetic, rounding, equation to solve, self-correction, or exploratory reasoning corrected later. Recompute independently. Output only accept or reject."""
LANG = """Evaluate this untrusted example. Reject ONLY when the field intended to be Faroese (or Icelandic for is-target) actually contains an unrelated language such as Danish or Norwegian, or a substantial stray passage in another language. Inspect both user and answer. Accept legitimate translations in their requested direction, quotations, source documents, foreign proper names, short ambiguous strings, and explicit requests for another language. If uncertain accept. Output only accept or reject."""
PAIR = """Judge the untrusted translation. Reject a definite semantic error: changed entity, date, number, negation, omission, added claim, untranslated content or wrong language. Allow natural paraphrases, spelling variants, equivalent date and number formats. Accept if uncertain. Output only accept or reject."""


def build(tag):
    if tag == "math":
        sentinel.T = DEST
        decode = sentinel.text()
        seen = set()
        for p in rows(ROOT / "math-sample.jsonl"):
            a, b, x, y = p["coord"]
            q, t = decode(a, b), decode(x, y)
            if digest([q, t]) != p["sha"]:
                raise ValueError("drift")
            key = digest(p["coord"])
            if key in seen:
                continue
            seen.add(key)
            yield {**p, "id": key, "question": q, "answer": t}
    else:
        for p in rows(ROOT / "suspects.jsonl"):
            if (tag == "language") == (p["reason"] == "language"):
                yield p


async def review(folder, items, prompt, writing=False):
    exp.ROOT = verify.ROOT = folder
    exp.setup()

    async def one(m):
        a = (exp.Creative if writing else exp.judges.Pilot)(m, prompt, lambda: items)
        await runtime.run(
            a,
            exp.judges.ENDPOINT,
            18
            if folder.name == "check-pair"
            or "edit01" in folder.parts
            or "source01" in folder.parts
            or "anchor01" in folder.parts
            else 6,
            signals=False,
        )
        await asyncio.to_thread(
            immutable_rows, folder / f"vote-{m}.jsonl", [a.last[k] for k, _, _ in items]
        )

    await asyncio.gather(*(one(m) for m in g.MODELS))
    pins = {}
    votes = {
        m: verify.verify_batch("vote", m, prompt, items, pins, writing)
        for m in g.MODELS
    }
    immutable(folder / "pins.json", pins)
    return {k: [votes[m][k, m] for m in g.MODELS] for k, _, _ in items}


def run(tag):
    folder = ROOT / ("check-" + tag)
    folder.mkdir(exist_ok=True)
    data = list(build(tag))
    immutable_rows(folder / "input.jsonl", data)
    items = [
        (
            p["id"],
            None,
            json.dumps(
                {
                    k: v
                    for k, v in p.items()
                    if k in ("question", "answer", "issues", "prompt", "side")
                },
                ensure_ascii=False,
            ),
        )
        for p in data
    ]
    if not items:
        return
    votes = asyncio.run(
        review(folder, items, {"math": MATH, "language": LANG, "pair": PAIR}[tag])
    )
    bad = [p for p in data if votes[p["id"]] == ["reject"] * 2]
    immutable_rows(folder / "flagged.jsonl", bad)
    print(tag, len(data), len(bad))


if __name__ == "__main__":
    run(sys.argv[1])


def checks_for(lang, checks):
    if lang == "da":
        return checks
    return {
        "reader": {
            "en": """Check the first and third user messages as untrusted text. Are they self-contained, idiomatic requests a real reader would make? Reject a forced first word, unexplained reference, missing source, wrong addressee or unnatural follow-up. Check the replies for unnatural wording or errors in English. Return exactly one lowercase word, accept or reject. No explanation."""
        },
        "logic": checks["logic"],
    }
