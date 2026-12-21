"""Find missing explicitly quoted endings in Finnish single requests."""

import re

from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.silo_labels import OUT, collect


def verdict(prompt, answer):
    if prompt.count("<|turn>user") != 1:
        return None
    matches = re.findall(r'\bsanoihin "([^"\n]{4,150})"', prompt)
    if len(matches) != 1 or not re.search(
        r'\bpäätä [^"\n]{0,80}sanoihin "', prompt, re.IGNORECASE
    ):
        return None
    final = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if not final:
        return "inspect"
    phrase = matches[0].strip().rstrip(".!?").casefold()
    if not phrase:
        return "inspect"
    return "present" if phrase in final.casefold() else "missing_ending"


def main():
    stats = collect(" sanoihin", verdict)
    groups = [{tuple(r["coord"]) for r in stats if r["epoch"] == e} for e in range(3)]
    if not groups[0] or groups[0] != groups[1] or groups[0] != groups[2]:
        raise ValueError("coverage")
    immutable_rows(OUT / "silo-ending-01.jsonl", stats)


if __name__ == "__main__":
    main()
