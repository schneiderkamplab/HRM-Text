"""Recompute totals including independently qualified local supplements."""

from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_quota.screen import ROOT
from scripts.dfm16_quota.status import TARGET, baseline, count, read

PILOT = "ce80eb4f7d66ed00e0ba6370521584c399e600eeb15548e2c90722886e7dff80"


def checked(folder, pin):
    m = folder / "manifest.jsonl"
    if file_hash(m) != pin:
        raise ValueError(m)
    for r in read(m):
        if file_hash(Path(r["path"])) != r["sha256"]:
            raise ValueError(r)
    return read(folder / "selected/edition-packets.jsonl")


def current():
    data = baseline() + checked(ROOT / "pilot", PILOT)
    count(data)
    return data


if __name__ == "__main__":
    data = current()
    for lang, n in count(data).items():
        print(lang, n, "remaining", TARGET - n)
