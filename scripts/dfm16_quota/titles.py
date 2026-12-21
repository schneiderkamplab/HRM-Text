"""Repair title-only mismatches and replay exact sentence answers. Quarantine until reviewed."""

import re
from collections import Counter

from dfm12.io import digest
from scripts.dfm16_quota import screen as s

FORMS = (
    "Jeg har kun en titel indtil videre. Hvilken historie kunne passe til »{}«?",
    "Kan du skrive en lille fortælling med overskriften »{}«?",
    "»{}« skal min historie hedde. Har du et bud på, hvordan den kunne lyde?",
    "Fortæl mig en historie, der hedder »{}«.",
    "Jeg er gået i stå efter titlen »{}«. Vil du skrive historien?",
    "Skriv en kort historie til titlen »{}«.",
    "Hvad kunne der ske i en historie med titlen »{}«? Skriv den gerne for mig.",
    "Jeg har fundet på en overskrift, »{}«. Kan du digte en historie til den?",
    "Lad os kalde den »{}«. Hvordan ville du fortælle historien?",
    "Min skrivegruppe har valgt titlen »{}«. Vil du give et eksempel på en historie til den?",
    "Kan du finde på en fortælling, der hedder »{}«?",
    "Jeg skal bruge en kort historie. Titlen er »{}«, resten bestemmer du.",
)


def propose(p, index):
    if p["language"] != "da" or set(s.flags(p)) - {"compound"} != {"double-request"}:
        return
    m = [dict(x) for x in p["messages"]]
    match = re.fullmatch(
        r"Hvad tænker du om »([^»«]+)« som titel på en fortælling\? Skriv selve historien\.",
        m[0]["content"],
    )
    if not match:
        return
    m[0]["content"] = FORMS[index % len(FORMS)].format(match[1])
    q = {
        **p,
        "messages": m,
        "author": "assistant-editor",
        "draft_author": p["author"],
        "parent": p["id"],
        "id": digest([p["id"], m]),
    }
    if set(s.flags(q)) - {"compound"}:
        raise ValueError(p["id"])
    return q


def deck():
    s.verify()
    seen = s.old.blocked()
    data = []
    for p in s.untouched():
        q = propose(p, len(data))
        if q and not seen & s.old.marks(q):
            seen.update(s.old.marks(q))
            data.append(q)
    return data


if __name__ == "__main__":
    data = deck()
    s.write(s.ROOT / "titles.jsonl", data)
    print(Counter(p["task"] for p in data))
