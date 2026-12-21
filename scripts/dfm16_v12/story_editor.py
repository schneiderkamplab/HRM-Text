"""Reviewed editorial exemplars. Preserve the untouched writer output alongside corrections."""

import asyncio

from dfm12.io import digest, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_pilot import execute
from scripts.dfm16_v12.story_workshop import MODELS, PREFIX, ROOT, packets

EDITION = "edited-01"
DRAFT = MODELS[1]
ANSWERS = {
    "en-150": """LOST PROPERTY

A silver key was handed in at a quarter to six. It has a scrap of blue wool tied through the loop.

Will the owner please collect it before the office closes at sunset?

Mrs Bell, if you are reading this, please send someone else this time. The last time you came in person we had to explain to the new clerk why your photograph is on the memorial wall.""",
    "en-151": """Rabbit: Give me back my lunch!
Squirrel: Your lunch? I only took my acorns.
Rabbit: In a paper bag?
Squirrel: Yes.
Rabbit: With a carrot on the front?
Squirrel: I thought that was a picture of a very long acorn.
Rabbit: Where's the bag now?
Squirrel: I buried it.
Rabbit: You buried my sandwich?
Squirrel: Well, if it grows, we can have one each.""",
    "en-152": "After falling into a hidden pond, Samuel finds himself in a land where creatures made of light have lived in shadow for ages. They want someone to bring back their joy, and Samuel promises to bring light back to their world.",
    "en-153": """You know how small I am compared with some of the fish on this reef. I used to feel it, too. When Peter the shark made fun of me, I felt miserable. Then I remembered what Mum always said. “You are strong inside.”

“You can't scare me!” I shouted. Peter laughed. He hadn't expected me to stand up to him.

Off I went through the coral, with Peter after me. Being little came in handy! I could zip through the gaps so fast that Peter finally wore himself out and stopped.

“You're faster than I thought,” he said.

I smiled. I could stand up for myself after all. That's when I started making friends with the rest of you and showing you how to be brave too.""",
    "da-150": """Jeg var ude i haven for at grave en regnorm op til min lillebror. Han ville så gerne se, hvilken ende der var forrest.

Spaden ramte en lille grøn dør i jorden. Jeg bankede på.

»Et øjeblik!«

Døren gik op på klem. En regnorm med briller på stak hovedet ud.

»Det er nu tredje gang i dag, at nogen graver mit tag op,« sagde den.

»Undskyld,« sagde jeg. »Vil du ikke nok blive stående lige sådan?«

Så spænede jeg hjem efter min lillebror.""",
    "da-151": """Ved søen fandt Anton en lygte, der rystede.
»Jeg er så bange for mørke,« peb den.
Anton tændte lygten og holdt den ud over vandet.
»Se, der er en lygte til!«
»Hvor godt,« sagde lygten.
»Så kan vi følges hjem.«""",
    "da-153": """Kære dagbog

Jeg marcherede så rank gennem det høje græs, men indeni var jeg helt fortabt. Hvor er alle mine venner blevet af? Vi plejede at grine sammen dagen lang. I går gik vi endda og lagde planer for fremtiden. Nu er jeg bare ked af det.

Hvorfor skulle den storm komme og skille os ad på et øjeblik? Jeg har ledt overalt. Jeg har kaldt, til jeg blev hæs. Så snart der bliver stille, kommer jeg til at tænke på alt det sjove, vi har lavet. Jeg savner dem, så det gør ondt.

Nu er jeg på vej hen til den gamle bakke, hvor vi plejede at lege. Måske kan jeg se dem fra toppen. Tænk, hvis de også leder efter mig! For hvert skridt tror jeg lidt mere på, at vi finder hinanden igen. Det hjælper.""",
    "da-162": "Et spejl fører en dreng tilbage i tiden til et slot, hvor han møder en ridder, der er bange for at slås med en drage. Sammen skræmmer de dragen væk med et trick, og ridderen lærer, at man godt kan være modig og gøre det rigtige, selv om man er bange.",
}
EDITS = {
    "en-151": [
        (
            "Make it a cheese sandwich. Keep the rest as it is.",
            "my sandwich",
            "my cheese sandwich",
        ),
        (
            "Could the last line be a joke about growing the cheese?",
            "Well, if it grows, we can have one each.",
            "Do you think we’ll get a cheese tree?",
        ),
        (
            "Give Rabbit a more polite opening, please.",
            "Give me back my lunch!",
            "Excuse me, could I have my lunch back?",
        ),
        (
            "Actually, I liked the angrier opening. Put that back but keep the cheese joke.",
            "Excuse me, could I have my lunch back?",
            "Give me back my lunch!",
        ),
    ],
    "da-151": [
        (
            "Kan du give lygten en lidt sjov lyd i starten?",
            "der rystede.",
            "der rystede, så glasset klirrede som en pose med marmorkugler.",
        ),
        (
            "Lad Anton tro, at lyden kommer fra hans egen lomme, før han finder lygten.",
            "Ved søen fandt Anton en lygte, der rystede, så glasset klirrede som en pose med marmorkugler.",
            "Det klirrede som en pose med marmorkugler. Anton mærkede efter i lommen. Den var tom. Så fik han øje på en lygte ved søen. Den rystede, så glasset klirrede.",
        ),
    ],
}
EVIDENCE = {
    "en-154": "She took water, snacks, and a flashlight.",
    "da-154": "De mødte en drilsk fe, der havde taget vennerne med for at lege. Maria fik straks en idé. Skulle de ikke løbe om kap?",
}


def dialogue(request, answer, edits):
    messages = [
        {"role": "user", "content": request},
        {"role": "assistant", "content": answer},
    ]
    for ask, old, new in edits:
        if not old.strip() or answer.count(old) != 1 or old == new or not ask.strip():
            raise ValueError("ambiguous revision")
        answer = answer.replace(old, new, 1)
        messages.extend(
            [{"role": "user", "content": ask}, {"role": "assistant", "content": answer}]
        )
    return messages


def build():
    for lang in ("en", "da"):
        base = ROOT / f"{PREFIX}-{lang}-{DRAFT}"
        briefs = list(packets(lang))
        if list(rows(str(base) + "-briefs.jsonl")) != briefs:
            raise ValueError("changed brief")
        drafts = list(rows(str(base) + ".jsonl"))
        if [r["id"] for r in drafts] != [p["id"] for p in briefs]:
            raise ValueError("coverage")
        for p, r in zip(briefs, drafts, strict=True):
            key = p["id"]
            if r["model"] != DRAFT or not r["decision"]:
                raise ValueError("missing draft")
            answer = ANSWERS.get(key, r["decision"])
            proof = EVIDENCE.get(key)
            if p["task"] == "qa" and (not proof or proof not in p["source"]):
                raise ValueError("evidence")
            yield {
                **p,
                "draft": DRAFT,
                "draft_sha256": digest(r),
                "edited": answer != r["decision"],
                "messages": dialogue(p["request"], answer, EDITS.get(key, [])),
                "evidence": proof,
            }


async def main():
    judges.OUT = ROOT / "journal"
    data = list(build())
    immutable_rows(ROOT / (EDITION + "-packets.jsonl"), data)
    items = [
        (
            p["id"],
            None,
            {k: p[k] for k in ("language", "task", "source", "messages", "evidence")},
        )
        for p in data
    ]
    await asyncio.gather(
        *(execute(EDITION + "-by-" + m, m, RULES, items) for m in MODELS)
    )


if __name__ == "__main__":
    asyncio.run(main())
