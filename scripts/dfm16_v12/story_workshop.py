"""One family per brief. Separate editorial direction, visible dialogue and evidence."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

PREFIX = "workshop-01"
DANISH = {
    153: """Dinosauren Anne marcherede rank gennem det høje græs. Uden vennerne følte hun sig fortabt. Før i tiden lo de sammen dagen lang. Hvor var de blevet af? Så sent som i går havde de lagt planer for fremtiden. Nu var hun så ked af det.

Stormen havde skilt dem ad på et øjeblik. Hvorfor skulle det dog ske? Anne havde ledt overalt og kaldt på dem, til hun blev hæs. Hver gang der blev stille, kom hun til at tænke på alt det sjove, de havde lavet sammen. Hun savnede dem, så det gjorde ondt.

Så tog Anne sig sammen og satte kurs mod den gamle bakke, hvor de plejede at lege. Måske kunne hun få øje på dem fra toppen. Tænk, hvis de også gik og ledte efter hende! For hvert skridt troede hun lidt mere på, at hun ville finde dem igen, og hun blev lettere om hjertet.""",
    154: """Oppe på sin bedstemors loft listede Maria rundt og fandt en gammel æske. I den lå der nogle mærkelige kort og en seddel. På sedlen stod der, at kortene kunne åbne en dør til en magisk verden. Det måtte Maria prøve.

Hun valgte et kort med en enhjørning på. Med ét blev rummet fyldt med lys, og så stod hun på en eng. Enhjørningen kom travende hen til hende. Dens manke glitrede.
»Du må hjælpe mig med at finde mine venner. De er blevet væk!« sagde den. Det kriblede i Maria af spænding.

Sammen ledte de højt og lavt. De mødte en drilsk fe, der havde taget vennerne med for at lege. Maria fik straks en idé. Skulle de ikke løbe om kap? Det ville feen gerne, og efter løbet var de alle sammen venner. Maria lærte, at man kan klare selv de sværeste problemer med lidt venlighed og sjov.""",
    162: """En lille dreng gik gennem skoven, helt opslugt af sine egne dagdrømme. En dag fandt han et spejl, der skinnede som sølv. Da han rørte ved det, blev han trukket gennem tiden. Han fik øje på et slot fuldt af riddere og drager!

Drengen mødte en ridder, der så trist ud.
»Jeg er alt for bange til at slås med dragen,« sagde ridderen.
Drengen følte sig modig. »Jeg kan hjælpe dig!«

De lagde en plan sammen. Ridderen lærte at stole på sig selv, og sammen gik de dragen i møde. Med et snedigt trick skræmte de den væk uden kamp. Ridderen takkede drengen.
»Du har vist mig, at mod ikke handler om at være fri for frygt, men om at gøre det rigtige.«
Drengen vendte hjem, stolt af sin nye ven.""",
}

# The third field is editor guidance, never part of a training message.
BRIEFS = {
    "en": {
        150: (
            "creative",
            "Could you write a tiny ghost story in the form of a lost-property notice? Someone has handed in a silver key, and the office closes at sunset.",
            "Let the last line change what we think the key opens. Stick to the matter-of-fact voice of a notice. No named characters.",
        ),
        151: (
            "revision",
            "I want a funny woodland scene for two kids to act out. A rabbit thinks a squirrel stole its lunch. Give them just the lines, with a speaker label on each line.",
            "Use Rabbit: and Squirrel: only. Start with an accusation. The mix-up should be plausible and the last line a joke. No stage directions.",
        ),
        152: (
            "summary",
            "Can you give me a two-sentence recap? I especially want to know what Samuel promises at the end.",
            "Distinguish the promise from its fulfilment.",
        ),
        153: (
            "rewrite",
            "Please tell this in Lena’s own words, as if she’s talking to the other fish after it all happened.",
            "Keep the events and the advice from her mother. No extra scenes or facts.",
        ),
        154: (
            "qa",
            "What did Mia pack for the desert? I only need the list.",
            "Answer concisely from the text.",
        ),
    },
    "da": {
        150: (
            "creative",
            "Kan du skrive et lille eventyr om en pige, der finder en dør i jorden? Det skal slutte med, at hun skynder sig hjem efter sin lillebror.",
            "Lad en helt konkret opdagelse forklare, hvorfor hun vil have sin lillebror med. Brug jegform og ingen navne.",
        ),
        151: (
            "revision",
            "Skriv en lille historie om en dreng ved en sø. Han finder en lygte, der er bange for mørke. Den skal være sjov at læse højt.",
            "Lad lygten tale. Giv drengen en praktisk idé, som hjælper lygten. Højst seks korte sætninger.",
        ),
        153: (
            "rewrite",
            "Vil du skrive det her som et dagbogsblad fra Anne? Stop samme sted som i historien.",
            "Bevar alle begivenheder og usikkerheden. Anne har endnu ikke fundet sine venner.",
        ),
        154: (
            "qa",
            "Hvorfor tog feen vennerne med, og hvad foreslog Maria så?",
            "Svar kort med dine egne ord ud fra teksten.",
        ),
        162: (
            "summary",
            "Hvad går historien ud på? Giv mig et kort resumé på to sætninger.",
            "Få både løsningen og det, ridderen lærer, med. Opfind ikke et bestemt trick.",
        ),
    },
}
SYSTEM = {
    "en": "Write only the requested text in idiomatic English. Follow the private editor note without mentioning it. Use fewer than 160 words. The reader only sees the request and your answer.",
    "da": "Skriv kun den ønskede tekst på mundret dansk. Følg redaktørens råd uden at nævne dem. Brug under 160 ord. Læseren ser kun opgaven og dit svar.",
}


def packets(lang):
    path = ROOT / f"{lang}-reserve.jsonl"
    scan = load(ROOT / f"{lang}-scan.json")
    pin = load(ROOT / "intake.json")["outputs"][path.name]["sha256"]
    if file_hash(path) != pin or pin != scan["reserve_sha256"]:
        raise ValueError("reserve changed")
    seeds = list(islice(rows(path), max(BRIEFS[lang]) + 1))
    for i, (task, prompt, note) in BRIEFS[lang].items():
        seed = seeds[i]
        if seed["family"] in scan["excluded"]:
            raise ValueError("excluded")
        source = ""
        if task not in ("creative", "revision"):
            source = seed["text"] if lang == "en" else DANISH[i]
            prompt += "\n\n" + source
        yield {
            "id": f"{lang}-{i}",
            "family": seed["family"],
            "language": lang,
            "task": task,
            "original": seed["text"],
            "source": source,
            "request": prompt,
            "note": note,
        }


async def generate(model):
    for lang in BRIEFS:
        data = list(packets(lang))
        name = f"{PREFIX}-{lang}-{model}"
        immutable_rows(ROOT / (name + "-briefs.jsonl"), data)
        labels = ("Editor", "Request") if lang == "en" else ("Redaktør", "Opgave")
        items = [
            (p["id"], None, f"{labels[0]}: {p['note']}\n\n{labels[1]}: {p['request']}")
            for p in data
        ]
        await execute(name, model, SYSTEM[lang], items, True)


async def main():
    judges.OUT = ROOT / "journal"
    await asyncio.gather(*(generate(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
