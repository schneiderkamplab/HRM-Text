"""Audit explicit verbatim spans from the last Finnish task input only."""

from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.silo_labels import OUT, collect


def verdict(prompt, answer):
    if "Tulosteen on oltava peräisin itse twiitistä." not in prompt:
        return None
    final = answer.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if not final:
        return "inspect"
    if final.casefold().strip('". ') not in prompt.casefold():
        return "absent"
    for start, stop in (
        ("Ongelma:", "Ratkaisu:"),
        ("Q:", "A:"),
        ("Syöte:", "Tuloste:"),
        ("syötteestä:", "tulosteesta:"),
        ("PROBLEM:", "SOLUTION:"),
    ):
        _, sep, end = prompt.rpartition(start)
        source, solution, tail = end.partition(stop)
        if sep and solution:
            break
    if (
        not sep
        or not solution
        or not source.strip()
        or tail.strip() != "<turn|>\n<|turn>model"
    ):
        return "inspect"
    if final in source:
        return "verbatim"
    if final.casefold().strip('". ') in source.casefold():
        return "format"
    return "absent"


def main():
    stats = collect(" itse", verdict)
    groups = [{tuple(r["coord"]) for r in stats if r["epoch"] == e} for e in range(3)]
    if not groups[0] or groups[0] != groups[1] or groups[0] != groups[2]:
        raise ValueError("coverage")
    immutable_rows(OUT / "silo-extractive-v2.jsonl", stats)


if __name__ == "__main__":
    main()
