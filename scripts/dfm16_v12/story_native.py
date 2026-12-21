"""Danish diagnostic. No intermediate translation for standalone fiction."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

NAME = "native-da-01"
PROMPTS = (
    "Kan du fortælle om en pige, der går alene i klitterne og får selskab på en lidt uventet måde? Det skal kunne læses højt ved sengetid.",
    "En lille dinosaur har fundet en blank sten. Hvad bruger den stenen til? Fortæl det, som om du er stenen.",
    "Jeg savner min morfars historier. Vil du digte en af dem om dengang, det regnede så meget, at han måtte ro i skole?",
    "To forfattere holder et hemmeligt møde på en café. Skriv scenen som en samtale, hvor de prøver at skjule for tjeneren, hvad de taler om.",
    "Skriv en kort, sjov klage til dem, der har lavet mit computerspil. Jeg kan flyve i spillet, men jeg kan ikke komme ned igen.",
    "Til vores hundeklubs blad vil jeg gerne have en lille reportage fra et optog, hvor hundene selv har valgt, hvad de skal klædes ud som.",
    "Alma vågner og finder en sti af knapper tværs gennem værelset. Hvor fører den hen? Brug korte sætninger, så hun selv kan læse historien.",
    "En dreng er på vej til en aftale i regnvejr. Lad hans paraply fortælle, hvorfor de kommer for sent.",
    "Kan du lave en skrøne om et vandfald, der løber opad? Den skal helst lyde nogenlunde troværdig i starten.",
    "Hun var skolens superhelt engang. Nu står skolen tom. Beskriv det øjeblik, hvor hun finder sin gamle madkasse.",
    "Min søn vil høre om en skattejagt i en mørk skov. Han er lidt bange for mørke, så lad det uhyggelige vise sig at være noget helt almindeligt.",
    "Hvad står der på prisskiltet på et timeglas, der kan give folk fem minutter af deres liv tilbage? Fortæl en hel lille historie på skiltet.",
    "Jeg skal bruge en ganske kort historie om en dreng, der bestiger byens højeste bakke for at få fred. Lad den ende med en replik.",
    "Skriv et postkort fra en nybegynder på skiferie. Det skal skinne igennem, at det går elendigt, selv om hun prøver at prale.",
    "En struds vil lære at flyve. Kan du skrive en lille fabel om dens første flyvetime uden at forklare moralen bagefter?",
    "Vi spiller teater i stuen. Giv os en scene for to søskende, der skal forklare, hvorfor der står et rumskib i køkkenhaven. Kun replikker.",
    "Et brev fra en huleforsker til den næste, der finder ind i hulen. Hvad har hun efterladt derinde, og hvorfor?",
    "Fortæl om en mor og hendes to børn, der finder deres egne fodspor i sneen på et sted, de aldrig har været før. Giv det en sjov forklaring.",
    "Jeg vil gerne læse en historie om den, der vasker superheltenes kapper, når alle andre er gået hjem.",
    "Kan du skrive en lille gyser om at fare vild i tågen på en bakketop? Slut med en lyd, så vi selv skal gætte, hvem der er der.",
)
SYSTEM = """Skriv kun selve teksten på mundret dansk. Brug højst 100 ord. Lad én konkret detalje gøre en forskel for handlingen. Undlad at tilføje en morale. Brug kun personnavne, hvis læseren selv har givet dig dem. Læs korrektur på bøjninger, sammensatte ord og tegnsætning."""


def briefs():
    path = ROOT / "da-reserve.jsonl"
    scan = load(ROOT / "da-scan.json")
    pin = load(ROOT / "intake.json")["outputs"][path.name]["sha256"]
    if file_hash(path) != pin or scan["reserve_sha256"] != pin:
        raise ValueError("reserve")
    for i, (prompt, r) in enumerate(
        zip(PROMPTS, islice(rows(path), 200, 220), strict=True)
    ):
        if r["family"] in scan["excluded"]:
            raise ValueError("excluded")
        yield {
            "id": f"{NAME}-{i:02}",
            "language": "da",
            "family": r["family"],
            "task": "creative",
            "request": prompt,
            "source": "",
            "original": r["text"],
        }


async def main():
    judges.OUT = ROOT / "journal"
    data = list(briefs())
    immutable_rows(ROOT / (NAME + "-sources.jsonl"), data)
    answers = await execute(
        NAME + "-first",
        MODELS[0],
        SYSTEM,
        [(p["id"], None, p["request"]) for p in data],
        True,
    )
    items = []
    for p in data:
        text = answers[p["id"]]
        if not text:
            p["hold"] = "incomplete"
            continue
        p["messages"] = [
            {"role": "user", "content": p["request"]},
            {"role": "assistant", "content": text},
        ]
        if len(text.split()) > 100:
            p["hold"] = "length"
        items.append(
            (
                p["id"],
                None,
                {"language": "da", "task": "creative", "messages": p["messages"]},
            )
        )
    immutable_rows(ROOT / (NAME + "-packets.jsonl"), data)
    if items:
        await execute(NAME + "-by-" + MODELS[1], MODELS[1], RULES, items)


if __name__ == "__main__":
    asyncio.run(main())
