"""Flag likely English connective intrusions for bilingual adjudication only."""

import json
import re
from collections import Counter

from scripts.dfm16_quality_exposure import OUT
from scripts.dfm16_quality_judges import RELEASE

PACKAGE = "dfm16-danish-foundation-models-icelandic-dyna-instruct-euro-multisynth-r1"
WORDS = re.compile(
    r"\b(therefore|however|because|furthermore|although|moreover|nevertheless|instead|especially|otherwise|whether|including|without|between|throughout)\b",
    re.IGNORECASE,
)


def main():
    stats = Counter()
    with (OUT / "icelandic-connectives.jsonl").open("w") as out:
        for path in sorted((RELEASE / "training-inputs").glob(PACKAGE + "--*.jsonl")):
            with path.open() as f:
                for i, row in enumerate(map(json.loads, f)):
                    stats["rows"] += 1
                    target = row["messages"][row["target_message_index"]]["content"]
                    matches = list(WORDS.finditer(target))
                    if matches:
                        stats["flagged"] += 1
                        stats.update({m[0].lower() for m in matches})
                        print(
                            json.dumps(
                                {
                                    "id": row["id"],
                                    "file": path.name,
                                    "index": i,
                                    "context": [
                                        target[max(0, m.start() - 45) : m.end() + 45]
                                        for m in matches
                                    ],
                                    "action": "review",
                                },
                                ensure_ascii=False,
                            ),
                            file=out,
                        )
    if stats["rows"] != 83803:
        raise ValueError(stats)
    (OUT / "icelandic-connectives.json").write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
