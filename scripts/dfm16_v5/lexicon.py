"""Find recurrent unrecognized prose for contextual review, never automatic deletion."""

import json
import re
from collections import Counter

from scripts.dfm16_v5.audit import RULES, D
from scripts.dfm16_validation.lexical import DIR, Dictionary, words


def prose(messages):
    for m in messages:
        if m["role"] not in ["user", "assistant"]:
            continue
        text = (m.get("content") or "").split("\n---")[0]
        yield re.sub(r"```.*?```|`[^`]*`|https?://\S+", " ", text, flags=re.DOTALL)


def main():
    data = list(map(json.loads, (D / "sample.jsonl").open()))
    with (D / "unknown.jsonl").open("w") as f:
        for lang in RULES:
            if not (DIR / (lang + ".dic")).exists():
                continue
            d = Dictionary(lang)
            counts = Counter()
            for r in data:
                if r["language"] != lang:
                    continue
                missing = {
                    w
                    for text in prose(r["messages"])
                    for w in words(text)
                    if len(w) > 3 and w.islower() and not d.check(w)
                }
                counts.update(missing)
                print(
                    json.dumps(
                        {"id": r["id"], "words": sorted(missing)}, ensure_ascii=False
                    ),
                    file=f,
                )
            print(
                lang,
                " ".join(f"{w}={n}" for w, n in counts.most_common(24)),
                flush=True,
            )
            d.close()


if __name__ == "__main__":
    main()
