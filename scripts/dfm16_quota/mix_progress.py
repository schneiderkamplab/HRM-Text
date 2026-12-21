"""Count accepted dialogues by campaign from registered review notes after edition verify."""
import json
from collections import Counter
from pathlib import Path

VERIFIED = Path("data/dfm16/quality-revision/quota-01/verified")
CATEGORIES = ("devices", "content", "language", "style")
TARGET = {"da": 500, "en": 125}


def progress(root=VERIFIED):
    number = 1897
    receipt = json.loads((root / "01897.jsonl").read_text())
    counts = {lang: Counter(original=n) for lang, n in receipt["totals"].items()}
    seen = set()
    while (path := root / f"{number+1:05}.jsonl").is_file():
        number += 1
        receipt = json.loads(path.read_text())
        for line in (root / receipt["folder"] / "ledger.jsonl").read_text().splitlines():
            row = json.loads(line)
            if row["action"] != "selected":
                continue
            if row["id"] in seen or row["manual"] != "pass" or row["votes"] != [["accept"] * 2] * 2:
                raise ValueError((number, row["id"]))
            seen.add(row["id"])
            prefix = row["note"].split()[0]
            category = "original"
            if prefix.startswith("special-"):
                category = prefix.removeprefix("special-")
                if category not in CATEGORIES:
                    raise ValueError(prefix)
            counts[row["lang"]][category] += 1
        for lang, counter in counts.items():
            if sum(counter.values()) != receipt["totals"][lang]:
                raise ValueError((number, lang, counter))
    if max(int(p.stem) for p in root.glob("[0-9][0-9][0-9][0-9][0-9].jsonl")) != number:
        raise ValueError("receipt gap")
    return number, counts


if __name__ == "__main__":
    number, counts = progress()
    print("Receipt", number)
    for lang, each in TARGET.items():
        total = sum(counts[lang].values())
        specialized = total - counts[lang]["original"]
        print(lang, "accepted", total, "remaining", 10000 - total,
              "specialized", specialized, "aim", each * len(CATEGORIES))
        targets = dict.fromkeys(CATEGORIES, each)
        targets["original"] = 10000 - each * len(CATEGORIES)
        for category, target in targets.items():
            n = counts[lang][category]
            print(lang, category, n, "guide", target, "difference", n - target)
