"""Add manually clear first attempts from previously unused Danish families."""

import csv
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12 import da_comparison
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_requests import NAME, ROOT, WRITER
from scripts.dfm16_v12.da_reverse import NAME as TRIAL
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_names import audit


def main():
    da_comparison.main()
    parent = ROOT / "bilingual-screen-13-packets.jsonl"
    if (
        file_hash(parent)
        != "dbf3ba3382e14287975ae328c7a1ad5ffa4c16498809fc12a02eefbc6a20f1cb"
    ):
        raise ValueError("parent")
    screen = ROOT / f"{NAME}-source-screen.jsonl"
    if (
        file_hash(screen)
        != "0750987223b75c2602224feaf48dba24854c77bbe4f9fec73735e73906d78ea3"
    ):
        raise ValueError("screen")
    eligible = {r["id"] for r in rows(screen) if not r["hold"]}
    report = ROOT / f"{TRIAL}-comparison.json"
    notes = Path(__file__).with_name("da_reverse.tsv")
    if load(report)["sha256"][notes.name] != file_hash(notes):
        raise ValueError("inspection")
    with notes.open() as f:
        clear = {
            r["id"]
            for r in csv.DictReader(f, delimiter="\t")
            if r["decision"] == "clear"
        }
    base = list(rows(parent))
    families = {p["family"] for p in base}
    packets = list(rows(ROOT / f"{TRIAL}-packets.jsonl"))
    checks = votes(
        ROOT / f"{TRIAL}-{WRITER}.jsonl",
        WRITER,
        {p["id"] for p in packets if not p.get("hold")},
    )
    selected = [
        p
        for p in packets
        if p["id"] in clear & eligible
        and checks.get(p["id"]) == "accept"
        and p["family"] not in families
    ]
    if not selected or audit(base + selected, base)["recurring"]:
        raise ValueError("cast or coverage")
    package(
        "bilingual-screen-14",
        base + selected,
        {
            "parent": file_hash(parent),
            "screen": file_hash(screen),
            "comparison": file_hash(report),
            "added": [p["id"] for p in selected],
        },
    )


if __name__ == "__main__":
    main()
