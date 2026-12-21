"""Blind paired comparison of source editing with and without style examples."""

import asyncio
from collections import Counter

from dfm12.io import digest
from scripts.dfm16_quota import pilot as p
from scripts.dfm16_quota.screen import ROOT, D, flags, read, write

OUT = ROOT / "paired-01"
PROMPTS = {
    "da": p.DA
    + """
Læseren har ikke set oplægget. Skriv en ny historie til læseren, som blot har bedt om at få fortalt noget. Giv personerne noget konkret at gøre og lad os se, hvordan det går. Bevar kernen i oplægget. Skær gentagelser væk. Lad sidste spørgsmål og svar handle om noget, der faktisk sker i historien. Undgå at gentage oplysninger i spørgsmålet, der afslører svaret. Brug 45–100 ord til selve historien.""",
    "en": p.EDIT
    + """
The reader has never seen the source. They are asking to hear a story from scratch. Make cause and effect visible through specific actions. Carry the premise through to a satisfying ending. Keep the story itself to 55–110 words. Ask about something that actually happened without giving away the answer in the follow-up.""",
}
EXAMPLES = {
    "da": """
Her er to eksempler på tonen og formatet. Brug kun personer, steder og handling fra dit eget oplæg. Find dine egne formuleringer.

Min søn vil høre en historie om en buschauffør, der får en uventet passager.
###
Bussen var tom, da Signe drejede ind på stationen. Så nøs det bag hende. Hun kiggede i spejlet. To lange ører stak op over et sæde.
»Har du billet?«
Kaninen nøs igen.
Ude på perronen stod en dreng med et tomt bur. Signe åbnede døren.
»Jeg tror, du har glemt en passager!«
###
Hvordan opdagede Signe kaninen?
###
Hun hørte et nys og fik øje på ørerne i spejlet.

Hvad med en lille fortælling om et tæppe, der kan flyve, men ikke tør?
###
Tæppet lå helt fladt på gulvet. Hver gang nogen sagde »op«, krøb det ind under sofaen. En aften tabte mor sin ring. Den trillede ind under reolen, hvor ingen kunne nå den.
»Bare en lille smule,« bad hun.
Tæppet løftede det ene hjørne, fiskede ringen frem og landede blødt på mors knæ.
###
Hvor gemte tæppet sig, når det blev bange?
###
Under sofaen.
""",
    "en": """
Two examples of voice and format follow. Keep the characters, setting and events of your own source. Use your own phrasing.

My nephew loves buses. Can you tell him a story about a driver with an unexpected passenger?
###
Jo pulled into the station with an empty bus. Or so she thought. Behind her, somebody sneezed. She checked the mirror. Two long ears poked up over the back of a seat.
“Got a ticket?”
The rabbit sneezed again.
Outside, a boy stood holding an empty cage. Jo opened the door.
“I think you left someone behind!”
###
How did Jo spot the rabbit?
###
She heard a sneeze and saw its ears in the mirror.

What about a flying carpet that's afraid of heights? I'd love a little story about that.
###
The carpet lay flat on the floor. Every time someone said “up,” it wriggled under the couch. One evening Dad dropped his ring. It rolled under the bookcase, just out of reach.
“Only a few inches,” he begged.
The carpet lifted one corner, scooped up the ring and landed softly on Dad's lap.
###
Where did the carpet hide when it got scared?
###
Under the couch.
""",
}
TASKS = {
    "da": (
        "Spørg om årsagen til en konkret handling.",
        "Spørg om en bestemt detalje, for eksempel et sted eller en genstand.",
    ),
    "en": (
        "Ask why a character did something specific.",
        "Ask for a concrete detail such as a place or object.",
    ),
}


def seeds():
    used = {
        q["family"]
        for path in [
            D / "selection.jsonl",
            ROOT / "reserve.jsonl",
            p.PILOT / "seeds.jsonl",
        ]
        for q in read(path)
    }
    data = []
    for q in read(D / "seeds.jsonl"):
        i = int(q["id"][3:])
        if 30032 <= i < 30048 and q["family"] not in used:
            data.append(
                {
                    **q,
                    "author": p.g.MODELS[i // 2 % 2],
                    "task": ("cause", "detail")[i % 2],
                }
            )
    if len({q["family"] for q in data}) != 32:
        raise ValueError("family overlap")
    return data


def items(batch, m):
    return [
        (q["id"], None, TASKS[q["language"]][int(q["id"][3:]) % 2] + "\n" + q["seed"])
        for q in batch
        if q["author"] == m
    ]


async def generate(folder, batch, prompt):
    p.exp.ROOT = folder
    p.exp.setup()

    async def one(m):
        rows = items(batch, m)
        a = p.exp.Creative(m, prompt, lambda: rows)
        await p.runtime.run(a, p.exp.judges.ENDPOINT, 6, signals=False)
        await asyncio.to_thread(
            p.immutable_rows,
            folder / f"vote-{m}.jsonl",
            [a.last[k] for k, _, _ in rows],
        )

    await asyncio.gather(*(one(m) for m in p.g.MODELS))


def parse(folder, lang, batch, prompt):
    p.verify.ROOT = folder
    pins = {}
    raw = {}
    for m in p.g.MODELS:
        raw.update(
            p.verify.verify_batch("vote", m, prompt, items(batch, m), pins, True)
        )
    write(folder / "pins.jsonl", [pins])
    data = []
    for q in batch:
        m = q["author"]
        r = p.unpack(q, "edit" if lang == "en" else "da", raw[q["id"], m], m)
        if r:
            data.append({**r, "id": digest([q["family"], r["messages"]])})
    write(folder / "drafts.jsonl", data)
    return data


async def main():
    OUT.mkdir(exist_ok=True)
    data = seeds()
    write(OUT / "seeds.jsonl", data)
    for lang, base in PROMPTS.items():
        batch = [q for q in data if q["language"] == lang]
        unique = {}
        for arm in ("plain", "examples"):
            folder = OUT / lang / arm
            prompt = base + (EXAMPLES[lang] if arm == "examples" else "")
            if not (folder / "drafts.jsonl").exists():
                await generate(folder, batch, prompt)
            drafts = parse(folder, lang, batch, prompt)
            print(
                lang,
                arm,
                len(drafts),
                Counter(f for q in drafts for f in flags(q)),
                flush=True,
            )
            unique.update({q["id"]: q for q in drafts})
        blind = [unique[k] for k in sorted(unique)]
        write(OUT / lang / "blind.jsonl", blind)
    for lang in PROMPTS:
        folder = OUT / lang
        for axis, rows, prompt in p.jobs(folder, read(folder / "blind.jsonl"), lang):
            axis.mkdir(exist_ok=True)
            if not (axis / "votes.jsonl").exists():
                votes = await p.review(axis, rows, prompt)
                write(
                    axis / "votes.jsonl",
                    [{"id": k, "votes": r} for k, r in votes.items()],
                )
            await asyncio.to_thread(p.old.build.verify_votes, axis, rows, prompt)


if __name__ == "__main__":
    asyncio.run(main())
