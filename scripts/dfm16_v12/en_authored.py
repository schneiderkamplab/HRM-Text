"""English editorial alternatives for unused creative families. Preserve model drafts."""

import asyncio

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_editor import dialogue
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_names import BASELINE, audit
from scripts.dfm16_v12.story_pilot import SOURCE, execute, judges
from scripts.dfm16_v12.story_sources import MODELS, ROOT

NAME = "en-authored-01"
EXAMPLES = {
    0: (
        "A superhero has borrowed a rocket without asking. What would the apology left on the pilot’s seat say?",
        """Sorry about the rocket. I was going to start over on another planet.

I got as far as the moon before I remembered who usually comes to the rescue when a spaceship goes missing.

I’ve filled the tank and put the seat back where you had it. There’s a small dent in the roof. That was there already.

The other one’s mine.""",
    ),
    35: (
        "My kid gets nervous about being on stage. Could you tell her a little story about a shy sunflower at a flower show? No pep talk, please.",
        """All morning the sunflower kept her face tucked behind a leaf.

From there she could see the back of the judge’s head. A tiny green caterpillar was making its way along the brim of his hat.

The judge took a step towards the roses.

“Duck!” called the sunflower.

He ducked just in time. A low branch brushed the top of his hat.

The caterpillar turned round and waved six little feet at her. She waved a leaf back.""",
    ),
    45: (
        "Give me a spooky scene in a clock shop, just two people talking. I want to read it aloud with my brother.",
        """“How much for that little clock?”
“Which one?”
“The one with the blue door.”
“Oh, you brought it back.”
“I’ve never been in here before.”
“You said you’d say that.”
“Who told you that?”
“You did. Look, you wrote it down.”
“That’s my handwriting.”
“Keep reading.”
“Whatever you do, don’t let him open the blue—”
“Too late.”""",
    ),
    50: (
        "I need a funny six-line poem for our beach cleanup flyer. Can you have a fisherman catch a message in a bottle?",
        """A fisherman hauled in a bottle of green,
The grubbiest bottle he’d ever seen.
He pulled out the cork and unrolled a note
In the neatest handwriting a crab ever wrote:
“Please come on Saturday. Bring a big sack.
And kindly don’t throw this bottle back.”""",
    ),
    60: (
        "Write a quiet bit of family history about a village quilt. Tell it through one square of cloth.",
        """The blue square by the windmill came from my uncle’s best shirt. You can still see the marks where the pocket was.

He wore it to every wedding in the village for thirty years. In the photos he’s always standing sideways, one hand pressed flat against his chest.

We used to think he was holding in his stomach.

Then my aunt gave us the pocket. Inside was a little paper bag of rice, folded over twice and fastened with a pin.""",
    ),
}


def build(data, examples=EXAMPLES, name=NAME):
    result = []
    for p in data:
        i = int(p["id"].split("-")[-1])
        if i not in examples:
            continue
        prompt, answer, *changes = examples[i]
        (edits,) = changes or [[]]
        if (
            p["id"] != f"fresh-03-{i:03}"
            or p["task"] != ("revision" if edits else "creative")
            or p["language"] != "en"
            or digest(p["text"]) != p["family"]
            or len(answer.split()) > 100
        ):
            raise ValueError(i)
        p.update(
            id=f"{name}-{i:03}",
            source="",
            direction=prompt,
            messages=dialogue(prompt, answer, edits),
        )
        validate(p)
        result.append(p)
    if len(result) != len(examples):
        raise ValueError("coverage")
    return result


async def main(
    name=NAME, examples=EXAMPLES, parent_version="09", baseline=BASELINE, version="10"
):
    judges.OUT = ROOT / "journal"
    parent = ROOT / f"bilingual-screen-{parent_version}-packets.jsonl"
    source = ROOT / "fresh-03-sources.jsonl"
    if (
        file_hash(parent) != baseline
        or file_hash(source)
        != "d5c23cce5b587746f77b4e2baba7dc53eb3c21ecd7e023fda9dbb19fee715a44"
    ):
        raise ValueError("input drift")
    base = list(rows(parent))
    edited = build(rows(source), examples, name)
    if audit(base + edited, base)["recurring"] or len(
        {p["family"] for p in base + edited}
    ) != len(base) + len(edited):
        raise ValueError("cast or family")
    path = ROOT / f"{name}-packets.jsonl"
    immutable_rows(path, edited)
    checks = {}
    for kind, prompt in [("source", SOURCE), ("dialogue", RULES)]:
        items = [
            (
                p["id"],
                None,
                p["text"]
                if kind == "source"
                else {k: p[k] for k in ("language", "task", "messages")},
            )
            for p in edited
        ]
        checks[kind] = await asyncio.gather(
            *(execute(f"{name}-{kind}-{m}", m, prompt, items) for m in MODELS)
        )
    selected = [
        p
        for p in edited
        if all(v[p["id"]] == "accept" for group in checks.values() for v in group)
    ]
    print([p["id"] for p in selected], flush=True)
    package(
        f"bilingual-screen-{version}",
        base + selected,
        {
            "parent": baseline,
            "source": file_hash(source),
            "authored": file_hash(path),
            "models": list(MODELS),
            "checks": checks,
        },
    )


if __name__ == "__main__":
    asyncio.run(main())
