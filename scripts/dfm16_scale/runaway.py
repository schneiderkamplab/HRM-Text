"""Hold destructive generation loops. Allow explicit repetition and leave document tasks alone."""

import re
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.inventory import OUT, T, array, sources
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable_rows


def severe(width, length, tail, prompt):
    if width < 512 or width * 5 <= length * 2 or tail > 2:
        return False
    return not re.search(
        r"repeat|repet|gentag|ig[eæ]n og igen|as many|forever|recur|consecutive|[0-9]{3,} times|重复|重複|繰り返|répét|wiederhol|ripet|повтор|반복",
        prompt,
        re.IGNORECASE,
    )


def main():
    if (
        file_hash(OUT / "loops.jsonl")
        != "00188c83254a7a285c8644d0add8b3677612de789437b27706350cfe94e8b221"
    ):
        raise ValueError("input drift")
    decode = text()
    data, _ = sources()
    hold = []
    excluded = {tuple(p["coord"]) for p in rows(OUT / "exclusions.jsonl")}
    excluded.update(
        tuple(p["coord"]) for p in rows(OUT / "math-repair/exclusions.jsonl")
    )
    tokens = array(T, "tokens.base")
    for p in rows(OUT / "loops.jsonl"):
        a, b, x, y = p["coord"]
        if tuple(p["coord"]) in excluded or p["range"] >= len(data):
            continue
        source = p["source"].split("__")[0]
        if source not in {
            "SYNTH",
            "nemotron_multilingual",
            "ampsmathematica",
            "dfm_dyna_instruct",
            "numinamath_1_5",
            "laerebogen_with_followups",
            "acereason",
            "dolci_instruct_sft",
            "dolci_instruct_sft_no_tools",
            "allenai_tulu_3_personas_math",
        }:
            continue
        q = decode(a, b)
        if not severe(p["width"], y, p["tail"], q):
            continue
        s = decode(x, y)
        t = tokens[x + p["start"] : x + p["start"] + p["width"]]
        if (
            digest([q, s]) != p["sha"]
            or len(t) != p["width"]
            or not np.array_equal(t[8:], t[:-8])
        ):
            raise ValueError("evidence")
        if p["unit"].strip() and p["unit"] * 3 in q:
            continue
        hold.append(
            {**p, "stage": data[p["range"]]["stage"], "reason": "periodic answer tail"}
        )
    print(len(hold), Counter(p["source"].split("__")[0] for p in hold))
    immutable_rows(OUT / "runaway.jsonl", hold)


if __name__ == "__main__":
    main()
