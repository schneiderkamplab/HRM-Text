"""Conservative phrase search in generated turns. Save contexts for adjudication."""

import gzip
import json
import re

from scripts.dfm16_pairs.synthetic import SYN
from scripts.dfm16_validation.blind import OUT

PATTERNS = {
    "fo": r"\b(?:vil|vildi|vilja|vildu|kundi|kunnu|hevði|hevdu|skal|skulu|kanst|kann|má|mátti) gerne\b|\b(?:besvar venligst|brug venligst|de følgende|jeg vil gerne)\b",
    "nn": r"\bein (?:stor )?(?:bestilling|skål)\b|\btil rådighet\b|\b(?:jeg ønsker|jeg vil|jeg har|hva er|hvis du|kan ikke|er ikke)\b",
}


def scan(lang, text):
    text = re.split(r"\n\s*---+\s*\n", text, maxsplit=1)[0]
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    for m in re.finditer(PATTERNS[lang], text, re.IGNORECASE):
        yield m[0].lower(), text[max(0, m.start() - 55) : m.end() + 65]


def main():
    with (OUT / "phrases.jsonl").open("w") as f:
        for lang in PATTERNS:
            for path in sorted(SYN.glob(lang + ".*.json")):
                with gzip.open(json.loads(path.read_text())["train"]) as data:
                    for idx, row in enumerate(map(json.loads, data)):
                        for turn, msg in enumerate(row["messages"]):
                            if msg["role"] not in ["user", "assistant"]:
                                continue
                            for phrase, context in scan(lang, msg["content"] or ""):
                                print(
                                    json.dumps(
                                        {
                                            "id": row["id"],
                                            "task": path.stem,
                                            "index": idx,
                                            "role": msg["role"],
                                            "turn": turn,
                                            "phrase": phrase,
                                            "context": context,
                                        },
                                        ensure_ascii=False,
                                    ),
                                    file=f,
                                )


if __name__ == "__main__":
    main()
