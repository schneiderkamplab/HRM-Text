"""One documented fidelity correction, preserving the original hold."""

import asyncio

from dfm12.io import digest, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_editor import EDITION, MODELS, ROOT, build
from scripts.dfm16_v12.story_pilot import FIDELITY, execute

FIX = EDITION + "-da154-v2"
SOURCE = """Uden en lyd fandt Maria en gammel æske på sin bedstemors loft. I æsken lå der nogle mærkelige kort og en seddel. På sedlen stod der, at kortene kunne åbne en dør til en magisk verden. Maria blev nysgerrig og besluttede sig for at prøve.

Hun valgte et kort med et billede af en enhjørning. Pludselig blev rummet fyldt med lys, og Maria stod på en eng. Enhjørningen travede hen til hende med glitrende manke.
»Du må hjælpe mig med at finde mine venner. De er blevet væk,« sagde den. Det kriblede i Maria af spænding.

Sammen ledte de højt og lavt. De mødte en drilsk fe, der havde taget vennerne med for at lege. Maria var hurtig til at finde på noget sjovt. Hun foreslog, at de skulle løbe om kap. Det gik feen med til, og efter løbet var de alle sammen venner. Maria lærte, at man kan løse ethvert problem med venlighed og sjov."""


def corrected():
    data = list(build())
    if data != list(rows(ROOT / (EDITION + "-packets.jsonl"))):
        raise ValueError("changed edition")
    (p,) = [p for p in data if p["id"] == "da-154"]
    p["prior_sha256"] = digest(p)
    p["request"] = p["request"].removesuffix(p["source"]) + SOURCE
    p["source"] = SOURCE
    p["messages"][0]["content"] = p["request"]
    p["evidence"] = (
        "De mødte en drilsk fe, der havde taget vennerne med for at lege. Maria var hurtig til at finde på noget sjovt. Hun foreslog, at de skulle løbe om kap."
    )
    return p


async def main():
    judges.OUT = ROOT / "journal"
    p = corrected()
    immutable_rows(ROOT / (FIX + "-packets.jsonl"), [p])
    for name, prompt, content in (
        ("fidelity", FIDELITY, {"original": p["original"], "dansk": p["source"]}),
        (
            "by",
            RULES,
            {k: p[k] for k in ("language", "task", "source", "messages", "evidence")},
        ),
    ):
        await asyncio.gather(
            *(
                execute(f"{FIX}-{name}-{m}", m, prompt, [(p["id"], None, content)])
                for m in MODELS
            )
        )


if __name__ == "__main__":
    asyncio.run(main())
