"""Find explicit Finnish requests for English translation for visible-answer inspection."""

import re
from collections import Counter

from tokenizers import Tokenizer

from dfm12.io import digest
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.silo_labels import BASE, OUT, TOKENIZER, collect, load


def verdict(prompt, answer):
    if prompt.count("<|turn>user") != 1:
        return None
    request = prompt.split("<|turn>user", 1)[1].strip()
    if not re.match(r"käännä englanniksi\b", request, re.IGNORECASE):
        return None
    final = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if not final:
        return "empty"
    if re.search(r"\b(the|is|of|and|to|are|this|my|you|i|a)\b", final, re.IGNORECASE):
        return "english_cue"
    return "inspect"


def main():
    stats = collect(" englanniksi", verdict)
    groups = [
        {tuple(r["coord"]): r["status"] for r in stats if r["epoch"] == e}
        for e in range(3)
    ]
    if not groups[0] or groups[0] != groups[1] or groups[0] != groups[2]:
        raise ValueError("coverage")
    print(Counter(groups[0].values()))
    immutable_rows(OUT / "silo-english-01.jsonl", stats)
    t = Tokenizer.from_file(str(TOKENIZER))
    data = load(BASE, "tokens.base")

    def decode(a, b):
        return t.decode(data[a : a + b].tolist(), skip_special_tokens=False)

    packets = []
    for a, b, x, y in sorted(groups[0]):
        packets.append(
            {
                "id": digest([a, b, x, y]),
                "prompt": decode(a, b)
                .split("<|turn>user", 1)[1]
                .split("<turn|>", 1)[0]
                .strip(),
                "answer": decode(x, y)
                .rsplit("<channel|>", 1)[-1]
                .removesuffix("<turn|>\n")
                .strip(),
            }
        )
    immutable_rows(OUT / "silo-english-visible.jsonl", packets)


if __name__ == "__main__":
    main()
