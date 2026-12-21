"""Re-edit overrepresented language from the spelling repair batch."""

import asyncio

from dfm12.io import digest
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_rescue.audit import ROOT, read, review, write
from scripts.dfm16_ten.editor import CHECK

FOLDER = ROOT / "variety"
EDITS = {
    261: [
        (
            "Den lyste i alle regnbuens farver og kastede en skygge over hele græsplænen",
            "De røde tomater lyste som små lamper, og hele græsplænen lå i skygge",
        )
    ],
    275: [
        (
            "der glimtede i alle regnbuens farver",
            "der spejlede både skyerne og hans stribede rygsæk",
        )
    ],
    278: [
        (
            "Nu lyste haven op i alle regnbuens farver",
            "Nu stod de gule morgenfruer tæt mellem blå kornblomster",
        )
    ],
    279: [
        (
            "Dens fjerdragt glimtede i alle regnbuens farver",
            "I solen skiftede fjerene fra grøn til kobberrød",
        )
    ],
    280: [
        (
            "Dens hus glitrede i alle regnbuens farver",
            "Gule og sorte striber snoede sig rundt om sneglehuset",
        )
    ],
    282: [
        (
            "begyndte væggene at glimte i alle regnbuens farver",
            "dansede små lyspletter hen over tapetet",
        )
    ],
    286: [
        (
            "Den lyste i alle regnbuens farver",
            "I det grønne skær fra perlen kunne hun se hver eneste åre i bladene",
        )
    ],
    288: [
        (
            "til at springe ud i alle regnbuens farver",
            "til at springe ud én efter én, som små vejvisere",
        )
    ],
    290: [
        (
            "Regnen trommede mod ruden, da Emil fandt den mærkelige mønt under sengen",
            "Emil ledte efter sin strømpe under sengen, da han fandt en mærkelig mønt",
        ),
        ("alle regnbuens farver og føltes varm", "lyset fra natlampen og føltes varm"),
    ],
    291: [("alle regnbuens farver", "turkis, rødt og guld")],
    292: [
        (
            "hvor planterne lyste i alle regnbuens farver",
            "hvor de hvide blomster lyste som lanterner i tusmørket",
        )
    ],
    293: [
        (
            "begyndte vingerne pludselig at funkle i alle regnbuens farver",
            "bredte der sig et sølvskær helt ud i vingespidserne",
        )
    ],
    294: [("alle regnbuens farver", "rødt og violet")],
    295: [
        (
            "glimtede det i alle regnbuens farver: dyre pensler, tuber med tyk oliemaling og ark af glitrende guldpapir",
            "fandt hun fine pensler, tuber med tyk oliemaling og ark af glitrende guldpapir",
        )
    ],
    296: [
        (
            "sommerfuglene bar på alle regnbuens farver",
            "blå sommerfugle fløj om kap mellem træerne",
        )
    ],
}


def candidates():
    base = read(ROOT / "selected/edition-packets.jsonl")
    for i, changes in EDITS.items():
        p = base[i]
        if "regnbuens farver" not in p["messages"][1]["content"]:
            raise ValueError(i)
        messages = apply(p, changes)
        yield {
            **p,
            "revision_of": p["id"],
            "messages": messages,
            "id": digest([p["parent"], messages]),
        }


def jobs(data):
    items = [(p["id"], None, [m["content"] for m in p["messages"]]) for p in data]
    for tag, v in CHECK.items():
        yield FOLDER / tag, items, v["da"]


async def main():
    data = list(candidates())
    for folder, items, prompt in jobs(data):
        folder.mkdir(parents=True, exist_ok=True)
        votes = await review(folder, items, prompt)
        write(folder / "votes.jsonl", [{"id": k, "votes": v} for k, v in votes.items()])
        print(folder, [i for i, v in enumerate(votes.values()) if v != ["accept"] * 2])


if __name__ == "__main__":
    asyncio.run(main())


def select():
    from scripts.dfm16_rescue import build
    from scripts.dfm16_ten.edition import export

    revised = list(candidates())
    checks = [build.verify_votes(*job) for job in jobs(revised)]
    decisions = {}
    base = read(ROOT / "selected/edition-packets.jsonl")
    for i, p in zip(EDITS, revised, strict=True):
        votes = [v[p["id"]] for v in checks]
        decision = build.eligible(p, votes)
        if decision == "edited":
            base[i] = p
        decisions[p["parent"]] = {
            "revision": p["id"],
            "revision_checks": votes,
            "revision_status": decision,
            "candidate": base[i]["id"],
        }
    ledger = [{**r, **decisions.get(r["id"], {})} for r in read(ROOT / "ledger.jsonl")]
    spans = set()
    for p in base:
        marks = build.grams(p["messages"][1]["content"], 9)
        if spans & marks:
            raise ValueError("repetition")
        spans.update(marks)
    if sum("regnbuens farver" in p["messages"][1]["content"] for p in base) != 3:
        raise ValueError("phrase count")
    write(FOLDER / "ledger.jsonl", ledger)
    export(base, FOLDER / "selected")
    for lang in ("da", "en"):
        write(
            FOLDER / f"stories-{lang}.jsonl",
            [{"messages": p["messages"]} for p in base if p["language"] == lang],
        )
