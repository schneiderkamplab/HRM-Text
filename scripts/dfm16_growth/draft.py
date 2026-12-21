import asyncio
from itertools import islice
from pathlib import Path
from unittest.mock import patch

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v13.expansion import writers as w

DIR = Path(__file__).parent
ROOT = w.ROOT.parent / "v13-growth-01"
OLD = w.OUT / "bilingual-02-packets.jsonl"


def briefs():
    seen = {r["family"] for r in w.briefs() + list(rows(OLD))}
    seen.update(r["family"] for r in w.exp.reference())
    seen.update(
        r["family"]
        for p in ["stories-01/seeds", "stories-02/briefs"]
        for r in rows(w.ROOT / (p + ".jsonl"))
    )
    result = []
    lines = (DIR / "briefs.txt").read_text().splitlines()
    if len(lines) != 24 or len(set(lines)) != 24 or not all(lines):
        raise ValueError("brief coverage")
    for j, l in enumerate(("da", "en")):
        path = w.BASE / f"{l}-reserve.jsonl"
        if (
            file_hash(path)
            != load(w.BASE / "intake.json")["outputs"][path.name]["sha256"]
        ):
            raise ValueError("reserve")
        forbidden = set(load(w.BASE / f"{l}-scan.json")["excluded"])
        for i, (r, q) in enumerate(
            zip(
                islice(rows(path), 30426, 30438),
                lines[12 * j : 12 * j + 12],
                strict=True,
            )
        ):
            if r["family"] in seen | forbidden:
                raise ValueError((l, i))
            seen.add(r["family"])
            result.append(
                {
                    "id": f"{l}{i:02}",
                    "family": r["family"],
                    "source": r["provenance"],
                    "request": q,
                    "language": l,
                }
            )
    return result


async def main():
    data = briefs()
    with patch.object(w, "OUT", ROOT), patch.object(w.exp, "ROOT", ROOT):
        w.exp.setup()
        immutable_rows(ROOT / "briefs.jsonl", data)
        await asyncio.gather(
            *(
                w.exp.run("draft-" + l, m, p, w.items(data, l), True)
                for m in w.MODELS
                for l, p in w.STYLE.items()
            )
        )
        immutable_rows(ROOT / "blind.jsonl", w.blind(data))


if __name__ == "__main__":
    asyncio.run(main())
