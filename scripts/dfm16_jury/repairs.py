"""Reversible local suggestions. Never train from these records."""

import re
from copy import deepcopy

from scripts.dfm16_jury.rules import flags
from scripts.dfm16_jury.sample import D, read

# Individually edited development cases. Keys identify the blind review.
PATCH = {
    58: [
        (
            "After knocking on door after door, an old man finally appeared on his porch.",
            "Alex knocked on door after door. At last, an old man stepped onto his porch.",
        )
    ],
    67: [("føltes som om,", "føltes, som om")],
    85: [("kæmpe sandslot", "kæmpesandslot"), ("kæmpe hop", "vældigt hop")],
    127: [
        ("kæmpe pizza", "kæmpepizza"),
        ("regbuens", "regnbuens"),
        ("så højt de kunne", "så højt, de kunne"),
        ("et kæmpe *splat*", "et højt plask"),
    ],
    177: [("flappede", "blafrede")],
    243: [("summed", "summede")],
    249: [("sit rede", "sin rede"), ("stige ombord i", "stige om bord i")],
    271: [("en knus", "et knus"), ("lige som kampen", "netop som kampen")],
    278: [
        ("its empty fuel tank", "a broken chain inside the engine"),
        (
            "They stripped the bike for parts until the engines hummed.",
            "The alien held a flashlight while Alex fitted the bicycle chain onto the gears. The engine hummed.",
        ),
    ],
    281: [
        ("knælede Lukas sig ned", "gik Lukas på knæ"),
        ("havde allerhelst været med", "ville så gerne være med"),
    ],
    289: [
        (
            "gennem stjernerne på en skydende stjerne",
            "hen over himlen på et stjerneskud",
        )
    ],
    309: [("kæmpe kaniner", "kæmpekaniner")],
    329: [("kæmpe scene", "kæmpescene")],
    331: [
        (
            "Hvad starter med E, slutter med E, men indeholder kun ét bogstav?",
            "Hvad har en klap, men ingen hænder, og kan rejse med et brev i maven?",
        )
    ],
    343: [("kæmpe regnbue", "kæmpestor regnbue")],
    409: [
        ("skiftede kæden", "pumpede dækkene, skiftede kæden"),
        (
            "og lyden af dæk, der maste sig gennem det bløde puddersne",
            "og hørte dækkene knirke i den bløde puddersne",
        ),
    ],
    433: [("bøge stamme", "bøgestamme"), ("skød sig afsted", "fór af sted")],
    447: [
        ("føltes det som om,", "føltes det, som om"),
        ("Den glødende musling", "Den glødende skal"),
    ],
    481: [("en af de små lysglimt", "et af de små lysglimt")],
    493: [("kæmpe trampolin", "kæmpetrampolin")],
    527: [("kæmpe bold", "kæmpebold"), ("kæmpe ryk", "vældigt ryk")],
    583: [("natte luft", "natteluft")],
}
LOCAL = {
    "regbuens": "regnbuens",
    "regnbuuer": "regnbuer",
    "summed": "summede",
    "en stjerneskud": "et stjerneskud",
    "en knus": "et knus",
    "det bløde puddersne": "den bløde puddersne",
    "en af de små lysglimt": "et af de små lysglimt",
    "forbauset": "forbavset",
}


def apply(p, changes):
    updated = deepcopy(p)
    for old, new in changes:
        if sum(m["content"].count(old) for m in updated["messages"]) == 0:
            raise ValueError(old)
        for m in updated["messages"]:
            m["content"] = m["content"].replace(old, new)
    if set(flags(updated)) & {"hint", "follow"}:
        raise ValueError(p["id"])
    return updated["messages"]


def proposals(data):
    for i, changes in PATCH.items():
        p = data[i - 1]
        if p["i"] != i or p["fold"] != "dev" or p["label"] == "clean":
            raise ValueError(i)
        yield {
            "id": p["id"],
            "i": i,
            "kind": "editorial",
            "changes": changes,
            "proposed": apply(p, changes),
        }
    excluded = {
        p["family"] for p in data + read(D.parent / "recovery-01/stories/holds.jsonl")
    }
    for p in read(D / "selection.jsonl"):
        if p["language"] != "da" or p["family"] in excluded:
            continue
        text = "\n".join(m["content"] for m in p["messages"])
        changes = [
            (old, new)
            for old, new in LOCAL.items()
            if old in text
            and text.count(old) == len(re.findall(r"\b" + old + r"\b", text))
        ]
        if changes:
            yield {
                "id": p["id"],
                "i": None,
                "kind": "spelling-or-agreement",
                "changes": changes,
                "proposed": apply(p, changes),
            }
