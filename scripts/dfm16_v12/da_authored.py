"""Separate editorial answers for the matched requests. Preserve model drafts."""

import asyncio

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.da_requests import REQUESTS
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_danish_pilot import MODELS, NAME, ROOT, briefs
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_editor import dialogue
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_pilot import execute, judges

ANSWERS = {
    0: """Lad være med at tænde lygten. Så smutter den.

Kig ud under granen ved brændeskuret. Der ligger så meget sne på de nederste grene, at de slæber hen ad jorden. Når der drysser lidt ned, er det ræven, der maser sig ud.

Der er kaffe på kanden endnu.""",
    5: """– Jeg holder døren! Skynd jer ind!
– Jeg kan ikke få min cykel fri!
– Slip den.
– Hvad?
– Jeg sagde, du skulle slippe den!
– Hold da op. Jeg troede slet ikke, du kunne råbe.
– Se op!
– Åh nej, taget!
– Ind med jer!
– Pyha. Tak. Hvordan vidste du, at de tagsten ville falde ned?
– Jeg har stået her i fem minutter og prøvet at sige det til jer.""",
    10: """Din mormor og jeg havde hver vores værelse på højskolen. Vi skrev til hinanden i sommerferien, og jeg gemte alle brevene i en skotøjsæske.

Den fandt jeg så igen, da vi flyttede. Helt nede i bunden lå der et brev med hendes adresse på. Jeg havde glemt at sende det.

Hun åbnede det med det samme.

»Nå,« sagde hun. »Så kan jeg da godt forstå, du blev så sur, da jeg ikke kom og hentede dig på stationen.«""",
    15: """Tirsdag, lidt i elleve

Jeg har fået alle fjerene væk fra trappen nu. Tror jeg.

Vingerne lå bag kufferten på loftet. Der var sådan to remme, ligesom på min skoletaske. Jeg tog dem på og gik hen til loftslemmen.

Det var meningen, jeg bare lige ville prøve fra det nederste trin.

Så nøs jeg.

Jeg har aldrig set vores lysekrone ovenfra før. Hvor er den dog støvet!""",
    20: """Da jeg kom op af vandet, var der kun mig tilbage på stranden. Selv isboden var lukket.

I det våde sand var der en stribe små, bare fodspor. De gik fra vandkanten lige hen til mit håndklæde.

Jeg løftede det i det ene hjørne.

»Jeg fryser stadig,« sagde en lille stemme.

Så trak nogen i det andet.""",
    25: """Kære superhelt

Nu er det tredje gang i denne uge, du har reddet min kat ned fra kirsebærtræet.

Jeg vil gerne bede dig om at lade den sidde.

Vi har nemlig en aftale, katten og jeg. Den holder stærene væk fra kirsebærrene, og jeg holder din far hen med snak, mens du graver tunnelen under hækken.

Den aftale skulle vi jo nødig lave om på.

Venlig hilsen
Din nabo i nummer ni""",
    35: """**Bussen bliver i byen**

For første gang i 14 år kunne byens beboere i morges tage bussen til stationen.

Da rådhusuret slog tolv i nat, ønskede samtlige 83 indbyggere sig rute 6 tilbage. På det sidste slag blinkede bussen ind til kantstenen foran kroen.

Kun én passager stod på ved første afgang.

»De andre ville også gerne med, men de kunne ikke huske, hvor de havde lagt deres rejsekort,« fortæller chaufføren.""",
    50: """Kære alle derhjemme

I skulle have set os i går på stranden ved Hvide Sande. Far lå på maven oven på tæppet, og jeg måtte løbe helt ned til molen efter posen med rundstykker.

Vi har fået sand i smørret igen. Mor siger, at det knaser så dejligt.

Kan I huske den røde drage, vi mistede herovre sidste efterår?

I morges kom den flyvende tilbage med tre små unger.""",
    55: """De havde ligget på tæppet så længe, at duggen var trængt igennem til albuerne. Barnet rykkede lidt nærmere og stak de kolde tæer ind under sin fars knæ.

En tynd hvid streg viste sig lige over skorstenen. Den var væk igen, inden barnet nåede at pege.

Faren havde stadig lukkede øjne.

Barnet trak forsigtigt i hans ene øre og lagde sig til at vente på det næste.""",
}


async def review_edition(name, edition, prior, expected, task, examples):
    judges.OUT = ROOT / "journal"
    parent = ROOT / f"bilingual-screen-{prior}-packets.jsonl"
    screen = ROOT / f"{NAME}-source-screen.jsonl"
    if (
        file_hash(parent) != expected
        or file_hash(screen)
        != "0750987223b75c2602224feaf48dba24854c77bbe4f9fec73735e73906d78ea3"
    ):
        raise ValueError("input drift")
    base = list(rows(parent))
    allowed = {r["id"] for r in rows(screen) if not r["hold"]}
    edited = []
    for i, p in enumerate(briefs()):
        if i not in examples:
            continue
        prompt, answer, edits = examples[i]
        if p["id"] not in allowed or p["task"] != task or len(answer.split()) > 100:
            raise ValueError(i)
        p.update(source="", direction=prompt, messages=dialogue(prompt, answer, edits))
        validate(p)
        edited.append(p)
    if len(edited) != len(examples) or cast(base + edited):
        raise ValueError("coverage or cast")
    path = ROOT / f"{name}-packets.jsonl"
    immutable_rows(path, edited)
    items = [
        (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
        for p in edited
    ]
    votes = await asyncio.gather(
        *(execute(f"{name}-{m}", m, RULES, items) for m in MODELS)
    )
    selected = [p for p in edited if all(v[p["id"]] == "accept" for v in votes)]
    package(
        edition,
        base + selected,
        {
            "parent": file_hash(parent),
            "screen": file_hash(screen),
            "authored": file_hash(path),
            "votes": dict(zip(MODELS, votes, strict=True)),
        },
    )


async def main():
    await review_edition(
        "da-authored-01",
        "bilingual-screen-07",
        "06",
        "4a3f731e346e26c1e49683dd144711137ce474200f82ee14f9541f0ead7c1a7e",
        "creative",
        {i: (REQUESTS[i // 5], answer, []) for i, answer in ANSWERS.items()},
    )


if __name__ == "__main__":
    asyncio.run(main())
