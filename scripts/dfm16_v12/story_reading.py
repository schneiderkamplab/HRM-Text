"""Fresh reading items. Ask only questions answerable from the visible text."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_pilot import FIDELITY, SOURCE, execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

PREFIX = "reading-01"
TEXTS = {
    174: """Stjernerne funklede, mens Kim stod og kiggede op på dem. Så fik hun en vild idé. »Tænk, hvis jeg kunne blive astronaut!« Hun greb sin notesbog og begyndte at lægge planer for en rejse til månen.

Mens hun skrev, så hun sig selv i en skinnende rumdragt. Hun forestillede sig, hvordan hun landede på månen og hoppede rundt i den svage tyngdekraft. Hun fik nye venner, lo sammen med månekaninerne og legede i det klare solskin.

Senere samme aften faldt Kim i søvn og drømte om sin rejse. Hun var stolt og spændt. Med sin fantasi kunne hun jo komme lige derhen, hvor hun ville. Hjertet bankede hurtigt ved tanken om månen, der bare ventede på hende.""",
    179: """Vinden hviskede sagte, da en dreng besluttede sig for at finde en måde at fortælle en pige, han godt kunne lide, hvad han følte for hende. Han ville lave en sjov skattejagt for at vise hende, at han holdt af hende. Han skrev et digt med ledetråde, der skulle føre hende til særlige steder i deres by. Fra hvert sted havde de et fælles minde. Det var spændende og lidt skræmmende.

Ved den sidste ledetråd fandt hun ham. Han stod og ventede med en buket blomster.
»Jeg håber, du kunne lide skattejagten!« sagde han.
Hun lo. »Den var fantastisk! Du fik mig til at føle mig som noget helt særligt!«
De satte sig sammen, og han fortalte hende, hvad han følte. Hun smilede, og de forstod begge to, at kærlighed handler om at turde tage en chance for at vise, at man holder af hinanden.""",
}
QUESTIONS = {
    174: (
        "Er Kim faktisk landet på månen, eller er det noget, hun forestiller sig? Hvad i teksten viser det?",
        "Hun forestillede sig, hvordan hun landede på månen og hoppede rundt i den svage tyngdekraft.",
    ),
    179: (
        "Hvorfor mon drengen valgte lige de steder til skattejagten?",
        "Fra hvert sted havde de et fælles minde.",
    ),
}


def packets():
    path = ROOT / "da-reserve.jsonl"
    scan = load(ROOT / "da-scan.json")
    if (
        file_hash(path) != scan["reserve_sha256"]
        or scan["reserve_sha256"]
        != load(ROOT / "intake.json")["outputs"][path.name]["sha256"]
    ):
        raise ValueError("reserve")
    seeds = list(islice(rows(path), max(TEXTS) + 1))
    for i, source in TEXTS.items():
        question, quote = QUESTIONS[i]
        if quote not in source or seeds[i]["family"] in scan["excluded"]:
            raise ValueError("source")
        yield {
            "id": f"da-{i}",
            "family": seeds[i]["family"],
            "source": source,
            "original": seeds[i]["text"],
            "evidence": quote,
            "request": question + "\n\n" + source,
            "task": "qa",
            "language": "da",
        }


async def main():
    judges.OUT = ROOT / "journal"
    data = list(packets())
    immutable_rows(ROOT / (PREFIX + "-sources.jsonl"), data)
    for name, prompt, items in (
        ("original", SOURCE, [(p["id"], None, p["original"]) for p in data]),
        (
            "fidelity",
            FIDELITY,
            [
                (p["id"], None, {"original": p["original"], "dansk": p["source"]})
                for p in data
            ],
        ),
    ):
        await asyncio.gather(
            *(execute(f"{PREFIX}-{name}-{m}", m, prompt, items) for m in MODELS)
        )
    writer, reviewer = MODELS[1], MODELS[0]
    answers = await execute(
        PREFIX + "-answers",
        writer,
        "Svar kort på mundret dansk. Hold dig til teksten.",
        [(p["id"], None, p["request"]) for p in data],
        True,
    )
    items = []
    for p in data:
        if not answers[p["id"]]:
            p["hold"] = "incomplete"
            continue
        p["messages"] = [
            {"role": "user", "content": p["request"]},
            {"role": "assistant", "content": answers[p["id"]]},
        ]
        p["draft"] = writer
        items.append(
            (
                p["id"],
                None,
                {
                    k: p[k]
                    for k in ("language", "task", "source", "messages", "evidence")
                },
            )
        )
    immutable_rows(ROOT / (PREFIX + "-packets.jsonl"), data)
    if items:
        await execute(PREFIX + "-by-" + reviewer, reviewer, RULES, items)


if __name__ == "__main__":
    asyncio.run(main())
