"""Fresh families for natural follow-ups, development only."""

import asyncio

from audit_pipeline import runtime
from dfm12.io import digest
from scripts.dfm16_quota.screen import ROOT, D, jobs, old, read, review, write
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten.source import DA, EDIT, g, unpack
from scripts.dfm16_v13 import experiment as exp
from scripts.dfm16_v13 import verify

PILOT = ROOT / "pilot"
TASKS = {
    "da": [
        "Spørg om en bestemt årsag, der står tydeligt i teksten.",
        "Bed om en ny slutreplik, der ændrer stemningen. Svar kun med replikken.",
        "Spørg, hvilken af to personer der gjorde noget bestemt.",
        "Bed om at få en enkelt handling fortalt i jegform af en af figurerne.",
    ],
    "en": [
        "Ask why something happened. The reason must be explicit.",
        "Ask for a different final line of dialogue that changes the mood. Return just that line.",
        "Ask which of two characters performed a specific action.",
        "Ask for a single incident retold in the first person by one of the characters.",
    ],
}
PROMPTS = {
    "da": DA
    + "\nHold dig til 50–85 ord i historien. Vis ændringen med en handling. Gør historien færdig. Ingen morale. Undgå standardnavne som Maja, Lukas og Ida. Brug ikke en fast indledning i læserens besked.",
    "en": EDIT
    + "\nKeep the story to 50–85 words. Resolve the central action. No moral. Avoid overused names like Lily and Max. Vary the opening of the reader request.",
}


def seeds():
    used = {
        p["family"] for p in read(D / "selection.jsonl") + read(ROOT / "reserve.jsonl")
    }
    return [
        {
            **p,
            "task": ("cause", "line", "actor", "perspective")[int(p["id"][3:]) % 4],
            "author": g.MODELS[int(p["id"][3:]) // 4 % 2],
        }
        for p in read(D / "seeds.jsonl")
        if 30000 <= int(p["id"][3:]) < 30032 and p["family"] not in used
    ]


async def write_batch(folder, lang, batch):
    exp.ROOT = verify.ROOT = folder
    exp.setup()
    pins = {}

    async def one(model):
        items = [
            (p["id"], None, TASKS[lang][int(p["id"][3:]) % 4] + "\n" + p["seed"])
            for p in batch
            if p["author"] == model
        ]
        a = exp.Creative(model, PROMPTS[lang], lambda: items)
        await runtime.run(a, exp.judges.ENDPOINT, 6, signals=False)
        await asyncio.to_thread(
            immutable_rows,
            folder / f"vote-{model}.jsonl",
            [a.last[k] for k, _, _ in items],
        )
        return verify.verify_batch("vote", model, PROMPTS[lang], items, pins, True)

    result = {}
    for v in await asyncio.gather(*(one(m) for m in g.MODELS)):
        result.update(v)
    write(folder / "pins.jsonl", [pins])
    data = []
    for p in batch:
        m = p["author"]
        q = unpack(p, "edit" if lang == "en" else "da", result[p["id"], m], m)
        if q:
            data.append({**q, "id": digest([p["family"], q["messages"]])})
    write(folder / "drafts.jsonl", data)
    return data


async def main():
    data = seeds()
    if len({p["family"] for p in data}) != 64:
        raise ValueError("pilot families")
    PILOT.mkdir(exist_ok=True)
    write(PILOT / "seeds.jsonl", data)
    batches = {}
    for lang in TASKS:
        batches[lang] = await write_batch(
            PILOT / lang, lang, [p for p in data if p["language"] == lang]
        )
    for lang, batch in batches.items():
        checks = []
        for axis, items, prompt in jobs(PILOT / lang, batch, lang):
            axis.mkdir(exist_ok=True)
            v = await review(axis, items, prompt)
            write(axis / "votes.jsonl", [{"id": k, "votes": r} for k, r in v.items()])
            checks.append(old.build.verify_votes(axis, items, prompt))
        write(
            PILOT / lang / "manual.jsonl",
            [
                p
                for p in batch
                if old.build.eligible(p, [c[p["id"]] for c in checks]) == "intact"
            ],
        )


if __name__ == "__main__":
    asyncio.run(main())
