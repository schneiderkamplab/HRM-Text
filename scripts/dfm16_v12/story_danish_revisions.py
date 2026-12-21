"""Danish multi-turn editing with exact replay of each change."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_bilingual import package
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_reading import MODELS, ROOT, RULES, SOURCE, execute, judges

NAME = "da-revisions-01"
DIALOGUES = {
    221: (
        "Vi skal bruge et skilt til et hul i parken, hvor der bor nogen, der holder dansefest. Kan du skrive det, som om det er dem, der har sat det op?",
        """Kære gæster i parken

Vi holder bal under græsset i aften. Følg musikken ned gennem hullet ved bænken.

Tag gerne en ven med. Vi er et ulige antal.

Hilsen dem nedenunder""",
        [
            (
                "Gør det til et maskebal. Ellers er det fint.",
                "holder bal",
                "holder maskebal",
            ),
            (
                "Skriv lige, at det begynder klokken syv.",
                "i aften.",
                "i aften klokken syv.",
            ),
            (
                "Vi dropper maskerne alligevel. Lad tidspunktet stå.",
                "holder maskebal",
                "holder bal",
            ),
        ],
    ),
    223: (
        "Skriv en lille historie i tre sætninger om en genert dreng, der øver sig i at sige noget højt oppe på et bjerg.",
        "På toppen af bjerget tog drengen en dyb indånding. »Må jeg være med?« hviskede han til en sten. Han øvede sig, til han kunne råbe det ud over hele dalen.",
        [
            (
                "Jeg vil gerne have en overraskelse i sidste sætning. Stenen skal svare ham.",
                "Han øvede sig, til han kunne råbe det ud over hele dalen.",
                "»Ja, hvis du vil stå på mål,« sagde stenen.",
            ),
            (
                "Kan han få lidt mere mod og spørge med helt almindelig stemme? Behold fodboldslutningen.",
                "hviskede han til en sten",
                "spurgte han en sten med ganske almindelig stemme",
            ),
        ],
    ),
    224: (
        "Jeg vil læse en lille uhyggelig historie højt om en kiste på loftet. Der skal være noget i den, der kender fortællerens navn.",
        """Jeg skubbede kisten hen under loftsvinduet. Der var et lille hul i låget, lige stort nok til at kigge igennem.

Inden jeg nåede at bøje mig ned, hviskede nogen mit navn nede i kisten.""",
        [
            (
                "Sæt en lyd ind, lige før stemmen kommer.",
                "Inden jeg nåede at bøje mig ned, hviskede nogen mit navn nede i kisten.",
                "Det kradsede på indersiden af låget. Så hviskede nogen mit navn nede i kisten.",
            ),
            (
                "Lad os få at vide, hvad der er i kisten, men først til allersidst.",
                "nede i kisten.",
                "nede i kisten.\n\nJeg løftede låget. Der lå min gamle dukke med begge hænder for munden.",
            ),
            (
                "Det bliver for meget med hænderne. Fjern kun den detalje.",
                "min gamle dukke med begge hænder for munden.",
                "min gamle dukke.",
            ),
        ],
    ),
    226: (
        "To gamle fisk mindes deres barndom ved et koralrev. Skriv fire replikker, og kald fiskene Prik og Stribe.",
        """Prik: Kan du huske, da vi legede gemmeleg her?
Stribe: Du gemte dig altid bag den samme koral.
Prik: Hvordan fandt du mig så hurtigt?
Stribe: Din hale stak ud.""",
        [
            (
                "Den anden replik afslører for meget. Lad Stribe fortælle, hvor længe de kunne blive ved.",
                "Du gemte dig altid bag den samme koral.",
                "Vi kunne blive ved fra morgen til aften.",
            ),
            (
                "Gør det tydeligt i sidste replik, at halen stadig stikker ud.",
                "Din hale stak ud.",
                "Din hale stak ud. Det gør den for resten stadig.",
            ),
        ],
    ),
    230: (
        "Skriv et par linjer til bagsiden af en børnebog om en pige, der falder ind i den bog, hun læser. Slut med et spørgsmål.",
        "Pludselig står hun midt i en skov af guld. Højt over trætoppene kan hun se sin egen tommelfinger holde siden nede. Hvad sker der, hvis hun bladrer?",
        [
            (
                "Kan vi begynde på hendes værelse, så man forstår, hvordan hun havner i skoven?",
                "Pludselig står hun",
                "Hun ligger på sengen og læser, da hun falder lige igennem papiret og lander",
            ),
            (
                "Byt guldskoven ud med noget, man kunne møde i en dansk skov. Jeg vil gerne beholde tommelfingeren.",
                "midt i en skov af guld",
                "mellem to bøgetræer",
            ),
            (
                "Jeg savner faktisk guldet. Giv bøgetræerne blade af guld.",
                "mellem to bøgetræer.",
                "mellem to bøgetræer med blade af guld.",
            ),
        ],
    ),
}


def replay(prompt, answer, edits):
    ms = []
    for request, old, new in [(prompt, None, None), *edits]:
        if old is not None:
            if answer.count(old) != 1 or old == new:
                raise ValueError("ambiguous edit")
            answer = answer.replace(old, new)
        ms.extend(
            [
                {"role": "user", "content": request},
                {"role": "assistant", "content": answer},
            ]
        )
    return ms


def packets():
    path = ROOT / "da-reserve.jsonl"
    scan = load(ROOT / "da-scan.json")
    if (
        file_hash(path) != scan["reserve_sha256"]
        or scan["reserve_sha256"]
        != load(ROOT / "intake.json")["outputs"][path.name]["sha256"]
    ):
        raise ValueError("reserve")
    for i, r in enumerate(islice(rows(path), max(DIALOGUES) + 1)):
        if i not in DIALOGUES or r["family"] in scan["excluded"]:
            continue
        ms = replay(*DIALOGUES[i])
        p = {
            "id": f"da-{i}",
            "language": "da",
            "family": r["family"],
            "source": "",
            "original": r["text"],
            "task": "revision",
            "request": ms[0]["content"],
            "messages": ms,
        }
        if i == 226:
            p["speakers"] = ["Prik", "Stribe"]
        validate(p)
        yield p


async def main():
    judges.OUT = ROOT / "journal"
    data = list(packets())
    path = ROOT / (NAME + "-packets.jsonl")
    immutable_rows(path, data)
    parent = ROOT / "bilingual-screen-05-packets.jsonl"
    if (
        file_hash(parent)
        != "ff38b072986a30c99111173142e639689d32cee76ca32e8569140922b5e49362"
    ):
        raise ValueError("parent")
    checks = {}
    for kind, prompt, content in [
        ("original", SOURCE, [p["original"] for p in data]),
        (
            "dialogue",
            RULES,
            [{k: p[k] for k in ("language", "task", "messages")} for p in data],
        ),
    ]:
        items = [(p["id"], None, v) for p, v in zip(data, content, strict=True)]
        results = await asyncio.gather(
            *(execute(f"{NAME}-{kind}-{m}", m, prompt, items) for m in MODELS)
        )
        for m, v in zip(MODELS, results, strict=True):
            checks[kind + "-" + m] = v
    kept = [p for p in data if all(v[p["id"]] == "accept" for v in checks.values())]
    print(len(data), len(kept), flush=True)
    total = list(rows(parent)) + kept
    if cast(total):
        raise ValueError("cast")
    package(
        "bilingual-screen-06",
        total,
        {"parent": file_hash(parent), "edits": file_hash(path), "checks": checks},
    )


if __name__ == "__main__":
    asyncio.run(main())
