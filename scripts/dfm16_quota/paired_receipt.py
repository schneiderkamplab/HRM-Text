"""Carry an empty repair ledger into the next selection, without retrying its votes."""

import fcntl
import re
import sys
from pathlib import Path

from scripts.dfm16_quota import linebatch
from scripts.dfm16_quota.supplement import BOOK, register, s


def combined(paths, empty, current):
    paths.append(Path(__file__).relative_to(Path.cwd()))
    parents = set()
    for tag in (empty, current):
        if (BOOK / tag).exists():
            raise ValueError("already registered")
        for draft, row in linebatch.reconcile(paths, tag):
            if row["parent"] in parents:
                raise ValueError("duplicate repair")
            parents.add(row["parent"])
            if (
                tag == empty
                and row["manual"] == "pass"
                and s.old.build.eligible(draft, row["votes"]) in ("edited", "intact")
            ):
                raise ValueError("prior batch has eligible rows")
            yield draft, dict(row, batch=tag)


def main(empty, current):
    if empty == current or not all(
        re.fullmatch(r"patch[0-9]+", t) for t in (empty, current)
    ):
        raise ValueError("invalid batch")
    with (BOOK / ".writers").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for receipt in BOOK.glob("*.jsonl"):
            folder = s.read(receipt)[0]["folder"]
            if folder.startswith("patch") and any(
                row.get("batch", folder) in (empty, current)
                for row in s.read(BOOK / folder / "ledger.jsonl")
            ):
                raise ValueError("already recorded")
        register(current, lambda paths: combined(paths, empty, current))


if __name__ == "__main__":
    main(*sys.argv[1:])
