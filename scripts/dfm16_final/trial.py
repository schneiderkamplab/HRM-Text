"""Reapply all inherited exclusions and swap a single draw per selected family."""

from dfm12.io import file_hash, load, rows
from scripts.dfm16_final.edition import TEN
from scripts.dfm16_final.select import FOLDER, ROOT, selection
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten import trial as ten

DEST = ROOT / "sample"
AUDIT = ROOT / "audit"
LEDGER = ROOT / "holds.jsonl"


def prepare():
    choices, data = selection()
    if choices != list(rows(ROOT / "choices.jsonl")) or data != list(
        rows(FOLDER / "edition-packets.jsonl")
    ):
        raise ValueError("selection")
    old = TEN / "holds.jsonl"
    if file_hash(old) != load(TEN / "changes.json")["ledger"]:
        raise ValueError("old ledger")
    holds = list(rows(old)) + [r for r in choices if r["action"] == "swap"]
    if len({tuple(r["coord"]) for r in holds}) != len(holds):
        raise ValueError("duplicate exclusion")
    immutable_rows(LEDGER, holds)
    immutable(
        ROOT / "changes.json",
        {
            "ledger": file_hash(LEDGER),
            "prior": file_hash(old),
            "selection": file_hash(ROOT / "choices.jsonl"),
        },
    )


def main():
    prepare()
    ten.ROOT, ten.FOLDER, ten.DEST, ten.AUDIT, ten.LEDGER = (
        ROOT,
        FOLDER,
        DEST,
        AUDIT,
        LEDGER,
    )
    ten.main()


if __name__ == "__main__":
    main()
