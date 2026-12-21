from scripts.dfm16_ten.judge import checks_for

"""Score frozen blind samples under the new rubrics. This is diagnostic only."""
import asyncio
from collections import Counter

from dfm12.io import rows
from scripts.dfm16_ten.editor import CHECK, review
from scripts.dfm16_ten.ratings import DIR, immutable


async def main():
    report = {}
    for lang in ("en",):
        pairs = []
        ratings = {}
        for r in ("a", "b"):
            for p, item, line in zip(
                rows(DIR / f"key-{r}.jsonl"),
                rows(DIR / f"blind-{r}.jsonl"),
                (DIR / f"{r}.txt").read_text().splitlines(),
                strict=True,
            ):
                if p["language"] == lang:
                    pairs.append((p["id"], None, item))
                    ratings[p["id"]] = line.split()[1]
        scores = [
            await review(DIR / "calibration2" / lang / tag, pairs, checks[lang])
            for tag, checks in checks_for(lang, CHECK).items()
        ]
        report[lang] = Counter(
            r
            + "-"
            + ("pass" if all(s[k] == ["accept"] * 2 for s in scores) else "hold")
            for k, r in ratings.items()
        )
    print(report)
    immutable(DIR / "calibration2.json", report)


if __name__ == "__main__":
    asyncio.run(main())
