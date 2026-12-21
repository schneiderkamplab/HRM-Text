"""Fresh matched requests. Demonstrations are writer context only."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

PROMPTS = {
    "en": {
        140: "Ten minutes to find her cat before Mum gets home. The house itself is trying to help. Can you tell that story for a six-year-old?",
        141: "A retired teacher is clearing out a cupboard of magical objects. One reminds her of a former pupil. Write the note she slips into the parcel when she sends it back.",
        145: "I need a tiny mystery for our school paper. A girl remembers things backwards. Let us solve it before she does.",
        146: "What would the last leader of a ruined city miss most? Give me a quiet scene about something ordinary she used to take for granted.",
    },
    "da": {
        140: "Min nevø er vild med robotter. Kan du lave en sjov historie om en gammel robot, der kommer til at spolere sin opfinders plan om at overtage verden?",
        141: "To venner spiller sammen på nettet. Den ene har lige kostet holdet sejren. Vis mig, hvordan de bliver gode venner igen. Kun replikker, tak.",
        145: "En mand står af toget og har glemt, hvad han skal i byen. Kan du skrive en lille krimi, hvor vi får et spor, før vi får løsningen?",
        146: "En dreng sidder altid alene og læser ved roserne i parken. Fortæl om den dag, han får en læsemakker. Det er til en, der lige har lært at læse.",
    },
}
BASE = {
    "en": "Give only the requested piece. Use fewer than 120 words. Choose a voice that suits the reader.",
    "da": "Skriv kun den tekst, der bliver bedt om. Brug under 120 ord. Skriv i et sprog, der passer til læseren.",
}
INTRO = {
    "en": "These pieces show how a concrete detail can carry a story. Use your own characters, details, wording and ending.",
    "da": "Her er et par eksempler på, hvordan en lille detalje kan bære en fortælling. Find selv på personer, detaljer, formuleringer og slutning.",
}
EXAMPLES = {
    "en": (
        "“You’ll need a bigger box,” said Dad.\n“It’s only a tooth.”\n“Yes,” he said, scratching the roof of the barn with one long green claw. “But it’s your first. Your granny will want to keep it.”",
        "For sale, one tandem. A little rust on the bell. The back saddle is almost new. My wife rode standing up, especially on the hills, where she liked to lean over my shoulder and tell me we were winning.",
    ),
    "da": (
        "»Må jeg godt få en bid?«\n»Du sagde jo, du ikke kunne lide sild.«\n»Det er heller ikke til mig.«\nUnder bordet slog en våd hale mod mit knæ.",
        "Da vi flyttede, tog far dørkarmen med. Mor rystede på hovedet. Hvad skulle vi dog med sådan et gammelt bræt? Så vendte han det om. Der var vi alle fire, streg for streg, med dato og navn. Selv min lillebror, der kun lige var begyndt at kunne stå.",
    ),
}


def inputs(lang):
    path = ROOT / f"{lang}-reserve.jsonl"
    scan = load(ROOT / f"{lang}-scan.json")
    if file_hash(path) != scan["reserve_sha256"]:
        raise ValueError("reserve changed")
    seeds = list(islice(rows(path), max(PROMPTS[lang]) + 1))
    for i, prompt in PROMPTS[lang].items():
        family = seeds[i]["family"]
        if family in scan["excluded"]:
            raise ValueError("excluded")
        yield {"id": f"{lang}-{i}", "family": family, "request": prompt}


async def generate(model):
    for lang in PROMPTS:
        data = list(inputs(lang))
        name = f"positive-01-{lang}-{model}"
        immutable_rows(ROOT / (name + "-requests.jsonl"), data)
        items = [(p["id"], None, p["request"]) for p in data]
        for arm in ("plain", "examples"):
            system = BASE[lang]
            if arm == "examples":
                system += "\n\n" + "\n\n".join((INTRO[lang], *EXAMPLES[lang]))
            await execute(name + "-" + arm, model, system, items, True)


async def main():
    judges.OUT = ROOT / "journal"
    await asyncio.gather(*(generate(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
