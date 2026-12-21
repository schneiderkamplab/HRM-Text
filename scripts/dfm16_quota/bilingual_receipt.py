"""Register both first-revision streams for one source window in a single receipt."""

import sys
from pathlib import Path

from scripts.dfm16_quota import english_revision, source_repair, supplement


def reconcile(paths, start):
    paths.append(Path(__file__).resolve().relative_to(Path.cwd()))
    for module in (source_repair, english_revision):
        yield from module.reconcile(paths, start)


def main(start):
    def checked(paths):
        # Called inside supplement.register's exclusive lock, after replay.
        for prefix in ("revised", "english_revision"):
            if (supplement.BOOK / f"{prefix}_{start}").exists():
                raise ValueError("language already registered")
        return reconcile(paths, start)

    supplement.register(f"revised_pair_{start}", checked)


if __name__ == "__main__":
    main(int(sys.argv[1]))
