"""Measure label vocabulary on customer satisfaction tasks with demonstrations."""

from collections import Counter

from dfm12.io import file_hash
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.silo_labels import OUT, collect


def classify(prompt, response):
    if (
        prompt.count("<|turn>user") != 1
        or "tyytyväinen vai tyytymätön?" not in prompt.casefold()
    ):
        return None
    final = (
        response.rsplit("<channel|>", 1)[-1]
        .removesuffix("<turn|>\n")
        .strip()
        .casefold()
        .rstrip(".")
    )
    if final in {"tyytyväinen", "tyytymätön"}:
        return "literal"
    if final == "täytetty":
        return "filled"
    return "inspect"


def main():
    data = collect(" tyytyväinen", classify)
    groups = [
        {(tuple(r["coord"]), r["status"]) for r in data if r["epoch"] == e}
        for e in range(3)
    ]
    if (
        not groups[0]
        or len(groups[0]) * 3 != len(data)
        or groups[1] != groups[0]
        or groups[2] != groups[0]
    ):
        raise ValueError("coverage")
    path = OUT / "silo-sentiment-01.jsonl"
    immutable_rows(path, data)
    immutable(
        OUT / "silo-sentiment-01.json",
        {
            "training_ready": False,
            "sha256": file_hash(path),
            "counts": Counter(v for k, v in groups[0]),
        },
    )


if __name__ == "__main__":
    main()
