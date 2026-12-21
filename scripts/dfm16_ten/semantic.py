"""Individually read comparison cases with material meaning changes or OCR damage."""

import asyncio

from scripts.dfm16_ten.translations import (
    PROMPT,
    ROOT,
    c,
    clean,
    immutable_rows,
    packet,
    review,
    rows,
)

FIX = {
    109: "For det andet fremhævede visse medlemsstater uddannelse (DK, FIN, S, UK) eller bemanding (E).",
    127: "SOM TAGER I BETRAGTNING, at Kongeriget Spanien og Den Portugisiske Republik tiltrådte De Europæiske Fællesskaber den 1. januar 1986,",
    633: "Afstemningen finder sted i dag, tirsdag den 15. januar 2008, kl. 12.00.",
    759: "The Council must tell Parliament this and explain why it made these changes.",
    1037: "Forsamlingen kan ikke opløses, hvis der erklæres undtagelsestilstand.",
    1144: "Unionen indfører om nødvendigt restriktive foranstaltninger, også kaldet sanktioner, hvis det er påkrævet for at nå ovennævnte mål.",
    1341: None,
    1744: None,
    1930: None,
    1987: "The directive also covers the construction and conversion of fishing vessels of no more than 100 GT.",
    2002: "Omkostningsanalyse",
    2506: "The data for the primary outcome measures, change in FEV1 as a percentage of the predicted value, are normally distributed.",
    2575: None,
    2752: "Germany",
    2773: None,
    3292: None,
}


async def main():
    data = list(rows(ROOT / "check-pair/input.jsonl"))
    folder = ROOT / "semantic"
    folder.mkdir(exist_ok=True)
    proposed = []
    for i, a in FIX.items():
        p = data[i]
        if p["reason"] != "control":
            raise ValueError(i)
        if a:
            q = clean(p)
            proposed.append(
                packet(p, q, a, "da" if "to Danish:" in q else "en", "translation")
            )
    immutable_rows(folder / "proposals.jsonl", proposed)
    votes = await review(folder / "audit", c.batch(proposed), PROMPT)
    keep = [p for p in proposed if votes[p["id"]] == ["accept"] * 2]
    print(len(keep))
    immutable_rows(folder / "kept.jsonl", keep)


if __name__ == "__main__":
    asyncio.run(main())
