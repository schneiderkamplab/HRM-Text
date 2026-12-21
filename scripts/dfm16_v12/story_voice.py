"""Matched development probe. Only the hand-written request is visible to the writer."""

import asyncio
from itertools import islice

from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_sources import MODELS, ROOT

REQUESTS = {
    "en": {
        120: "Our village newsletter has a tiny fiction corner. Could you do a funny piece about a map found in an attic that leads to the local haunted house? Tell it like a bit of village gossip.",
        121: "My son likes picking which path to take on our walks. Can you tell him a bedtime story where the paths in the woods get to choose for once?",
        125: "Two friends have just swum in an underground river for the first time. Give me the scene on the bus home. Neither of them wants to admit how scared they were.",
        126: "I need a silly mystery for my class to solve. A dinosaur is locked in a puzzle room with a pile of notes. Give us a fair clue before you reveal how it gets out.",
        130: "What would a village dance look like from the point of view of a giant trying to join in? Make it a little diary entry.",
        131: "I'd love a winter tale about the youngest bear in a family figuring out how to brighten up their den. Something warm and ordinary, no magic.",
        135: "Can you make up a campfire yarn about an owl big enough to block out the moon? Leave us wondering if the storyteller made the whole thing up.",
        136: "Tell me a fable about a heart that took shelter in a cave. Let me work out the moral for myself.",
    },
    "da": {
        120: "Min datter er lige begyndt at læse selv. Kan du lave en lille gyser om en dukke, der bliver ved med at larme? Den skal ende sjovt, så hun tør sove bagefter.",
        121: "Hvad laver de egentlig i den hemmelige sandslotsklub, når vi andre er gået hjem fra stranden? Fortæl det, som om du selv har været med.",
        125: "Jeg mangler et sagn til en byvandring. Det må gerne handle om et spøgelse under en bro, hvor folk plejer at ønske sig noget.",
        126: "To venner er blevet uvenner. Den ene vil have ro til at tegne, den anden øver sig på en sang. Lad dem finde en løsning, og fortæl det hele med replikker.",
        130: "Kan du skrive en lille historie til vores spejderblad om en dreng, der vil til månen i en raket af kviste og blade? Gerne med lidt selvironi.",
        131: "En forfatter er faret vild i tunnellerne under byen. Det eneste, hun har i lommen, er slutningen på en historie. Hvordan kommer hun hjem?",
        135: "Vil du digte en godnathistorie om en pige, der hænger sine drømme til tørre mellem stjernerne? Den er til en på fire.",
        136: "Jeg skal bruge en kort, ret pinlig historie om at stå på skateboard i et computerspil. Skriv den som en besked til en god ven.",
    },
}
SYSTEM = {
    "en": "Answer with the requested story alone. Keep it under 200 words.",
    "da": "Skriv kun selve fortællingen. Hold den på under 200 ord.",
}


def requests(lang):
    path = ROOT / f"{lang}-reserve.jsonl"
    scan = load(ROOT / f"{lang}-scan.json")
    if file_hash(path) != scan["reserve_sha256"]:
        raise ValueError("changed reserve")
    seeds = list(islice(rows(path), 137))
    for i, prompt in REQUESTS[lang].items():
        family = seeds[i]["family"]
        if family in scan["excluded"]:
            raise ValueError("excluded source")
        yield {"id": f"{lang}-{i}", "family": family, "request": prompt}


async def main():
    judges.OUT = ROOT / "journal"
    for lang in REQUESTS:
        batch = list(requests(lang))
        immutable_rows(ROOT / f"voice-{lang}-requests.jsonl", batch)
        items = [(p["id"], None, p["request"]) for p in batch]
        await asyncio.gather(
            *(
                execute(f"voice-{lang}-{m}", m, SYSTEM[lang], items, True)
                for m in MODELS
            )
        )


if __name__ == "__main__":
    asyncio.run(main())
