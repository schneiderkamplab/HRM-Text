"""Preserve clear answers verbatim. Edit only repetitive English requests before fresh review."""

import asyncio
import copy
import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_draft_check import MODELS, NAME, ROOT, assemble
from scripts.dfm16_v12.story_gate import collision_index, validate
from scripts.dfm16_v12.story_pilot import SOURCE, execute

VERSION = NAME + "-selected"
REQUESTS = {
    2: "In one sentence, what changes for Emmanuel during his gym session?",
    7: "My daughter missed the story about the jester. Could you recap it in two sentences, ending with what happened to the city?",
    8: "Retell Emmanuel’s story for a younger reader. Keep the tournament result the same.",
    17: "I have room for fewer than 40 words in my reading journal. Can you sum up the expedition and what the travellers discover about their purpose?",
    22: "Give me a single sentence that covers both the rocket launch and what the boy takes away from it.",
    25: "The new community music hall is keeping me up every night. Draft a funny but formal complaint to the council from a grumpy neighbour. The musicians are all playing at once and none of them are in time.",
    27: "How did Otter and the turtle get out of that predicament? Two sentences should do.",
    36: "I need a bit of dialogue for a night bus scene. Two strangers are talking, and one wants the other to believe in a kingdom in the sky. Can you work the name Ada into it?",
    37: "Summarise Maria’s dive and the promise she makes afterwards. Please stay under 40 words.",
    47: "What happens at the festival? Tell me the story in two sentences, including the ending.",
    57: "Could I get a plot summary in under 40 words? Keep the ending open if the story does.",
    58: "I'd like to read the harvest festival story to a child. Can you tell it in simpler language?",
    62: "Boil the exchange of letters down to a single sentence. How does Samuel feel by the end?",
    67: "I’m making a reading log. Please give me two sentences on what the boy makes and how it affects people.",
    72: "I missed part of the story. Can you catch me up on what Jose and Maria wrote to each other and how it helped?",
    75: "A young scout in my tabletop game feels too small to matter. Give me a campfire legend an old veteran could tell to reassure him that he’s part of something bigger. Just the veteran’s words, please.",
    77: "Keep the recap under 40 words. Where does Rita go, and what does she learn?",
    82: "Sum up Samuel’s pursuit of revenge and what it costs him in one sentence.",
    91: "Viola has eaten so much fudge at the Chocolate Palace that she’s wedged in the doorway. Can you write her frantic complaint to the shop? Make it funny and let her try to sound very formal.",
    97: "For a quick plot recap, how do the parrot and the rabbit become friends? Include the outcome in fewer than 40 words.",
}
FOLLOW = {
    36: (
        "Tell us why Ada went looking for the kingdom. She’s trying to prove she belongs there.",
        "I like that idea. Could the speaker put it a bit more poetically?",
    ),
    76: (
        "The dragon laughing is a bit tame. Can it do something sillier?",
        "Go even bigger. I want the kids to laugh at what happens to us.",
    ),
    91: (
        "Instead of sending pastry chefs, could management get some structural engineers involved?",
        "Make that rescue sound like a full-blown emergency.",
    ),
}


def select():
    path = ROOT / (NAME + "-packets.jsonl")
    data = list(rows(path))
    expected = assemble()
    if (
        len(data) != 100
        or [{k: v for k, v in p.items() if k != "collisions"} for p in data] != expected
    ):
        raise ValueError("packet identity")
    notes = Path(__file__).with_name("fresh_inspection.tsv")
    with notes.open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    manual = {int(r["index"]): r for r in entries}
    parsed = {i for i, p in enumerate(data) if "hold" not in p}
    if (
        len(entries) != len(manual)
        or manual.keys() != parsed
        or any(not r["evidence"].strip() for r in entries)
    ):
        raise ValueError("inspection coverage")
    selected = []
    for i, p in enumerate(data):
        if i not in parsed or manual[i]["decision"] != "clear" or p["collisions"]:
            continue
        r = copy.deepcopy(p)
        r["parent_sha256"] = digest(p)
        if i in REQUESTS:
            r["messages"][0]["content"] = REQUESTS[i] + (
                "\n\n" + p["source"] if p["source"] else ""
            )
        if i in FOLLOW:
            for m, content in zip(r["messages"][2::2], FOLLOW[i], strict=True):
                m["content"] = content
        validate(r)
        if r["messages"][1::2] != p["messages"][1::2]:
            raise ValueError("altered answer")
        selected.append(r)
    if collision_index(selected):
        raise ValueError("collision")
    return selected, manual, notes


async def main():
    judges.OUT = ROOT / "journal"
    selected, manual, notes = select()
    immutable_rows(ROOT / (VERSION + "-packets.jsonl"), selected)
    items = [(p["id"], None, p["text"]) for p in selected]
    await asyncio.gather(
        *(execute(VERSION + "-source-" + m, m, SOURCE, items) for m in MODELS)
    )
    items = [
        (
            p["id"],
            None,
            {
                k: p.get(k)
                for k in ("language", "task", "source", "messages", "evidence")
            },
        )
        for p in selected
    ]
    await execute(VERSION + "-by-" + MODELS[0], MODELS[0], RULES, items)
    keys = {NAME + f"-{i:03}" for i in manual}
    first = votes(ROOT / (NAME + "-by-" + MODELS[0] + ".jsonl"), MODELS[0], keys)
    matrix = Counter(
        (r["decision"], first[NAME + f"-{i:03}"]) for i, r in manual.items()
    )
    immutable(
        ROOT / (NAME + "-inspection.json"),
        {
            "training_ready": False,
            "manual_sha256": file_hash(notes),
            "packets_sha256": file_hash(ROOT / (NAME + "-packets.jsonl")),
            "structural": 100 - len(manual),
            "comparison": [[*k, v] for k, v in matrix.items()],
        },
    )
    print(matrix)


if __name__ == "__main__":
    asyncio.run(main())
