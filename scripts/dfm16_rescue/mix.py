"""Rebuild from the common parent with v1 holds and reviewed stories."""

import sys

from dfm12.io import file_hash, load, rows
from scripts.dfm16_final import floor
from scripts.dfm16_final import trial as prior
from scripts.dfm16_rescue import variety
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten import trial as ten
from scripts.dfm16_ten.edition import export, normalized

ROOT = variety.FOLDER / "combined"
FOLDER = ROOT / "selected"
AUDIT = ROOT / "audit"
DEST = ROOT / "sample"
PARENT = "0c224413543b710df2e4ea4220c92c1003c7bde8491926b77e6c331b86ab3153"


def prepare():
    if file_hash(prior.ROOT / "manifest.json") != PARENT:
        raise ValueError("v1")
    variety.select()
    ROOT.mkdir(exist_ok=True)
    data = []
    for folder in (prior.FOLDER, variety.FOLDER / "selected"):
        path = folder / "edition-packets.jsonl"
        if file_hash(path) != load(folder / "edition-render.json")["packets_sha256"]:
            raise ValueError(path)
        data.extend(rows(path))
    for keys in (
        [p["id"] for p in data],
        [p["family"] for p in data],
        [normalized(p["messages"][0]["content"]) for p in data],
    ):
        if len(set(keys)) != 3250:
            raise ValueError("duplicate")
    export(data, FOLDER)
    immutable_rows(ROOT / "holds.jsonl", list(rows(prior.LEDGER)))
    for name in ("changes", "suffix", "backing"):
        immutable(ROOT / (name + ".json"), load(prior.ROOT / (name + ".json")))
    immutable(
        ROOT / "selection.json",
        {
            "parent": PARENT,
            "stories": file_hash(variety.FOLDER / "ledger.jsonl"),
            "packets": file_hash(FOLDER / "edition-packets.jsonl"),
        },
    )
    immutable(
        ROOT / "sources.json",
        {
            **load(prior.ROOT / "sources.json"),
            "stories": "SimpleStories/SimpleStories. Local research only. Per-dialogue revision and source row in selected/edition-packets.jsonl.",
        },
    )


def main():
    if "floor" in sys.argv:
        floor.DEST, floor.ROOT = DEST, ROOT
        floor.main()
        return
    prepare()
    ten.ROOT, ten.FOLDER, ten.DEST, ten.AUDIT, ten.LEDGER = (
        ROOT,
        FOLDER,
        DEST,
        AUDIT,
        ROOT / "holds.jsonl",
    )
    ten.main()


if __name__ == "__main__":
    main()
