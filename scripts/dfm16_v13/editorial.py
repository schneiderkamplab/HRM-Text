"""Reconcile the blind Codex review against the paired diagnostic results."""

from collections import Counter, defaultdict
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v13.analysis import contrast
from scripts.dfm16_v13.assessment import CRITERIA, blind
from scripts.dfm16_v13.experiment import LANGS, ROOT
from scripts.dfm16_v13.paired import ARMS

NOTES = Path(__file__).with_name("inspection.tsv")


def reconcile(packets, visible, key, lines):
    if (visible, key) != blind(packets):
        raise ValueError("blind draw drift")
    by_id = {p["id"]: p for p in packets}
    result = {}
    for i, (v, k, line) in enumerate(zip(visible, key, lines, strict=True)):
        index, marks, evidence = line.split("\t")
        if (
            index != str(i)
            or digest(v) != k["hash"]
            or k["id"] in result
            or len(marks) != len(CRITERIA)
            or set(marks) - set("01?")
            or not evidence.strip()
        ):
            raise ValueError(f"invalid note {i}")
        result[k["id"]] = (by_id[k["id"]], marks)
    return result


def main():
    if (
        file_hash(NOTES)
        != "74e767aa7e466757e491e4379aee45938f07a19b94e8082cf2c48bf7728fccbc"
    ):
        raise ValueError("inspection drift")
    report = load(ROOT / "results.json")
    proof = load(ROOT / "verified.json")
    if (
        file_hash(ROOT / "verified.json") != report["verified"]
        or file_hash(ROOT / "diagnostics.jsonl") != report["diagnostics"]
        or any(file_hash(ROOT / f) != h for f, h in proof["pins"].items())
    ):
        raise ValueError("result drift")
    notes = reconcile(
        *(list(rows(ROOT / f"{name}.jsonl")) for name in ("packets", "blind", "key")),
        NOTES.read_text().splitlines(),
    )
    diagnostics = {p["id"]: p for p in rows(ROOT / "diagnostics.jsonl")}
    summary = {}
    for lang in LANGS:
        matched = defaultdict(dict)
        arms = {arm: Counter() for arm in ARMS}
        for k, (p, marks) in notes.items():
            if p["language"] != lang:
                continue
            arm = p["arm"]
            count = arms[arm]
            clear = marks == "111"
            count["n"] += 1
            count["clear"] += clear
            count["defect"] += "0" in marks
            count["uncertain_only"] += not clear and "0" not in marks
            for kind, mark in zip(CRITERIA, marks, strict=True):
                count[kind] += mark == "1"
            auto = all(v == "accept" for v in diagnostics[k]["votes"].values())
            count["auto"] += auto
            count["auto_with_defect"] += auto and "0" in marks
            count["screen_with_defect"] += (
                diagnostics[k]["screen_pass"] and "0" in marks
            )
            matched[p["family"]][arm] = clear
        if len(matched) != 20:
            raise ValueError("coverage")
        summary[lang] = {"arms": arms, "paired": contrast(matched.values())}
    print(summary)
    immutable(
        ROOT / "editorial.json",
        {
            "training_ready": False,
            "notes": file_hash(NOTES),
            "results": file_hash(ROOT / "results.json"),
            "summary": summary,
        },
    )


if __name__ == "__main__":
    main()
