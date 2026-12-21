"""Matched creative diagnostic with authored Danish prompts, never a new family."""

import asyncio

from dfm12.io import rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_danish_pilot import JUDGE, NAME, ROOT, WRITER, briefs
from scripts.dfm16_v12.story_editor import dialogue
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_pilot import execute, judges

TRIAL = "da-requests-01"
STYLE = """Skriv kun den ønskede tekst på mundret dansk. Højst 100 ord. Undlad personnavne, forord og forklaringer."""
REQUESTS = (
    "Vi skiftes til at holde øje med ræven ved hytten. Skriv en seddel til den næste på vagt om, hvordan sneen afslører den, selv i mørke.",
    "Til skolekomedien mangler vi en scene med tre elever i stormvejr. Den stille i klassen får endelig de andre til at høre efter. Kun replikker, tak.",
    "Fortæl som min morfar om dengang han fandt en hel kasse breve fra sin ungdom. Hvad var det, han havde glemt at sende?",
    "En pige finder et par vinger på loftet og prøver dem i smug. Hvad skriver hun i sin dagbog den aften?",
    "Giv mig et lille gys fra stranden. Der skal være et spor i sandet, der går lige hen til fortællerens håndklæde.",
    "Min søn leger superhelt i gården. Lav et sjovt klagebrev fra naboen, der er træt af at blive reddet.",
    "Jeg skal læse højt for min nevø. Digt et lille folkeeventyr om et kongerige i bjergene, som kun de vildfarne kan finde.",
    "Hvad ville der stå i lokalavisen, hvis hele byen fik det samme nytårsønske opfyldt? Skriv en lille artikel.",
    "Fortæl i jegform om en pinlig fejl på en regnvejrsdag. Det skal have noget med en lånt paraply at gøre.",
    "Forestil dig, at du fra dit køkkenvindue ser nogen gå på eventyr i en have midt om natten. Fortæl, hvad du ser, så man kan mærke, hvor nervøs du er.",
    "Skriv et postkort hjem fra en blæsende ferie ved Vesterhavet. Gem overraskelsen om dragen til sidste linje.",
    "Et barn venter på et stjerneskud. Beskriv et stille øjeblik mellem barnet og dets far uden at lade dem sige noget.",
    "Hvordan oplever en kat det, når dens ejer spiller på nettet med en ny ven? Lad katten selv fortælle det med et glimt i øjet.",
    "Min datter er lidt urolig i aften. Kan du lave en godnathistorie om to venner og et skattekort, der ender trygt derhjemme?",
    "Jeg skriver en sketch om to pensionister i bussen, der tror, at pigen på altanen er hemmelig agent. Hvordan kunne deres samtale lyde?",
    "Vi sidder om bålet og fortæller røverhistorier. Giv mig en om dengang jeg fik svar på et brev til en stjerne.",
    "En vaskebjørn åbner spisested i skoven. Fortæl om de første tre dage som tre korte notater i dens dagbog.",
    "Hjælp mig med et undskyldningsbrev til min søster. Jeg kom til at slippe en skygge løs fra hendes gamle bog. Find selv på hvordan.",
    "Lad en slidt blyant fortælle om sin sidste tegning i haven.",
    "Et barn finder en nøgle med mærkelige tegn på. Skriv en lille scene i nutid, hvor vi oplever det hele gennem barnets øjne.",
)


async def main(trial=TRIAL, writer=WRITER, judge=JUDGE):
    if {writer, judge} != {WRITER, JUDGE}:
        raise ValueError("reviewer independence")
    judges.OUT = ROOT / "journal"
    data = [p for p in briefs() if p["task"] == "creative"]
    allowed = {
        r["id"] for r in rows(ROOT / f"{NAME}-source-screen.jsonl") if not r["hold"]
    }
    if len(set(REQUESTS)) != 20 or any(p["id"] not in allowed for p in data):
        raise ValueError("coverage")
    items = [(p["id"], None, q) for p, q in zip(data, REQUESTS, strict=True)]
    raw = await execute(f"{trial}-{writer}", writer, STYLE, items, True)
    checks = []
    for p, q in zip(data, REQUESTS, strict=True):
        p["direction"] = q
        p["source"] = ""
        answer = raw[p["id"]]
        if not answer or len(answer.split()) > 100:
            p["hold"] = "missing or over length"
            continue
        p["messages"] = dialogue(q, answer, [])
        try:
            validate(p)
        except ValueError as exc:
            p["hold"] = str(exc)
            continue
        checks.append(
            (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
        )
    immutable_rows(ROOT / f"{trial}-packets.jsonl", data)
    if checks:
        await execute(f"{trial}-{judge}", judge, RULES, checks)


if __name__ == "__main__":
    asyncio.run(main())
