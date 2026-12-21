"""Recompute exact allocations and smoke-test all new story draws."""

from scripts.dfm16_story5 import qualify

from .build import DEST

if __name__ == "__main__":
    qualify.OUT = DEST
    qualify.main()
