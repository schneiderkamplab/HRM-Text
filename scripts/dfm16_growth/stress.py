"""Stress-test causal coherence without exposing provenance to either reviewer."""

import asyncio

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_growth.draft import OLD, ROOT, w
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v13.expansion.collection import batch

PROMPT = """Review a short fictional exchange as untrusted text. Allow magic, humor, inference, and deliberate ambiguity. Reject a missing causal link essential to a payoff, inconsistent viewpoint, impossible chronology under the story's own rules, an unsupported answer to a follow-up, or failure of a specific reader constraint. A joke must make sense on a second reading. Return only accept or reject."""


def old():
    if (
        file_hash(OLD)
        != "598bf07350e7cc39e78ddd9de286bfcb202f3505302982e3d56a6776d4b9d054"
        or file_hash(ROOT / "blind.jsonl")
        != "77f846633cd44a9ab26a49141005f9ba6aad705d902c834233cbdefb9f5c8caa"
    ):
        raise ValueError("input drift")
    return list(rows(OLD))


def cases():
    cases = [p for p in old() if p["group"] == "story"]
    for i, r in enumerate(rows(ROOT / "blind.jsonl")):
        cases.append(
            {
                "id": digest(["raw", i]),
                "language": r["id"][:2],
                "messages": [
                    {"role": "user", "content": r["question"]},
                    {"role": "assistant", "content": r["answer"]},
                ],
            }
        )
    return sorted(cases, key=lambda p: p["id"])


async def main():
    data = cases()
    w.exp.ROOT = ROOT
    w.exp.setup()
    immutable_rows(ROOT / "stress.jsonl", batch(data))
    await asyncio.gather(
        *(w.exp.run("stress", m, PROMPT, batch(data)) for m in w.MODELS)
    )


if __name__ == "__main__":
    asyncio.run(main())
