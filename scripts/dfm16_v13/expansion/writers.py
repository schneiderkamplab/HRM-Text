"""Generate two independent drafts and freeze an anonymized editorial queue."""

import asyncio
from itertools import islice
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_sources import normalized
from scripts.dfm16_v13.stories.campaign import BASE, MODELS, STYLE, exp

ROOT = BASE.parents[1] / "v13"
OUT = ROOT / "writing-03"
DIR = Path(__file__).parent


def briefs():
    prior = (
        list(rows(ROOT / "stories-01/seeds.jsonl"))
        + list(rows(ROOT / "stories-02/briefs.jsonl"))
        + exp.reference()
    )
    families = {p["family"] for p in prior}
    used = {normalized(p["request"]) for p in rows(ROOT / "stories-01/pairs.jsonl")}
    used.update(
        normalized(p["request"] if "request" in p else p["messages"][0]["content"])
        for p in prior
        if "request" in p or "messages" in p
    )
    data = []
    for lang in STYLE:
        path = BASE / f"{lang}-reserve.jsonl"
        scan = load(BASE / f"{lang}-scan.json")
        if (
            file_hash(path) != scan["reserve_sha256"]
            or scan["reserve_sha256"]
            != load(BASE / "intake.json")["outputs"][path.name]["sha256"]
        ):
            raise ValueError("reserve")
        source = list(islice(rows(path), 30414, 30426))
        for line in (DIR / "prompts.tsv").read_text().splitlines():
            l, i, form, q = line.split("\t")
            if lang != l:
                continue
            r = source[int(i)]
            if (
                normalized(q) in used
                or r["family"] in families
                or r["family"] in scan["excluded"]
            ):
                raise ValueError("collision")
            used.add(normalized(q))
            families.add(r["family"])
            data.append(
                {
                    "id": f"{l}-{int(i):02}",
                    "family": r["family"],
                    "source": r["provenance"],
                    "seed": r["text"],
                    "language": l,
                    "request": q,
                    "form": form,
                }
            )
    if len(data) != 24 or len({(p["language"], p["form"]) for p in data}) != 24:
        raise ValueError("coverage")
    return data


def items(data, l):
    return [(p["id"], None, p["request"]) for p in data if p["language"] == l]


def blind(data):
    entries = []
    for l in STYLE:
        for m in MODELS:
            for r, (k, _, q) in zip(
                rows(OUT / f"draft-{l}-{m}.jsonl"), items(data, l), strict=True
            ):
                if r["id"] != k or r["model"] != m or not r["decision"]:
                    raise ValueError("writer")
                entries.append(
                    (
                        digest([k, m]),
                        {"id": k, "question": q, "answer": r["decision"].strip()},
                    )
                )
    return [p for _, p in sorted(entries)]


async def main():
    data = briefs()
    exp.ROOT = OUT
    exp.setup()
    immutable_rows(OUT / "briefs.jsonl", data)

    async def write(m):
        for l, prompt in STYLE.items():
            await exp.run("draft-" + l, m, prompt, items(data, l), True)

    await asyncio.gather(*(write(m) for m in MODELS))
    immutable_rows(OUT / "blind.jsonl", blind(data))


if __name__ == "__main__":
    asyncio.run(main())
