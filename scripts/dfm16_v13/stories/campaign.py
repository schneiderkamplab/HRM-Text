"""Small editorial batches, with source identity and blinded review."""

import asyncio
from itertools import islice
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_sources import normalized
from scripts.dfm16_v13 import experiment as exp
from scripts.dfm16_v13.experiment import BASE, MODELS

ROOT = exp.ROOT.parent / "stories-02"
BRIEFS = Path(__file__).with_name("briefs.tsv")
STYLE = {
    "da": "Svar på dansk som en erfaren dansk børnebogsforfatter. Skriv mundret, så teksten er god at læse højt. Giv personerne noget konkret at gøre, og lad slutningen hænge sammen med det, der sker undervejs. Undgå højtidelige billeder, indledende kommentarer og en morale. Læs korrektur på køn, bøjning og ordvalg inden du svarer. Følg den ønskede form. Kun selve teksten, typisk 40 til 100 ord.",
    "en": "Write for the ear in everyday English. Give the characters something specific to do and let the ending grow from it. Follow the reader's format and viewpoint. Prefer a distinctive voice to stock descriptions. No introduction or moral. Return only the piece, usually 40 to 100 words.",
}


def build():
    prior = list(rows(ROOT.parent / "stories-01" / "seeds.jsonl")) + exp.reference()
    used = {p["family"] for p in prior}
    seen = {normalized(p["messages"][0]["content"]) for p in exp.reference()}
    out = []
    for lang in STYLE:
        path = BASE / f"{lang}-reserve.jsonl"
        scan = load(BASE / f"{lang}-scan.json")
        if (
            file_hash(path) != scan["reserve_sha256"]
            or scan["reserve_sha256"]
            != load(BASE / "intake.json")["outputs"][path.name]["sha256"]
        ):
            raise ValueError("reserve")
        pool = list(islice(rows(path), 30400, 30414))
        for line in BRIEFS.read_text().splitlines():
            l, i, form, q = line.split("\t")
            if l != lang:
                continue
            r = pool[int(i)]
            if (
                r["family"] in used
                or r["family"] in scan["excluded"]
                or normalized(q) in seen
            ):
                raise ValueError("duplicate or excluded")
            used.add(r["family"])
            seen.add(normalized(q))
            out.append(
                {
                    "id": f"{lang}-{int(i):02}",
                    "language": l,
                    "form": form,
                    "request": q,
                    "family": r["family"],
                    "seed": r["text"],
                    "source": r["provenance"],
                }
            )
    if len({(p["language"], p["form"]) for p in out}) != 24 or len(out) != 24:
        raise ValueError("coverage")
    return out


def setup():
    exp.ROOT = ROOT
    exp.setup()


async def main():
    data = build()
    setup()
    immutable_rows(ROOT / "briefs.jsonl", data)

    async def write(m):
        for lang, prompt in STYLE.items():
            items = [
                (p["id"], None, p["request"]) for p in data if p["language"] == lang
            ]
            await exp.run("write-" + lang, m, prompt, items, True)

    await asyncio.gather(*(write(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
