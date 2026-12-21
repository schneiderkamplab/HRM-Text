import json
from pathlib import Path

BASE = Path("data/dfm16/quality-revision/recovery-01/fo")


def read(path):
    with (BASE / path).open() as f:
        return list(map(json.loads, f))


def reserve():
    used = {p["id"] for p in read("final/edition-packets.jsonl")}
    votes = [
        {p["id"] for p in read(f) if p["decision"] == "accept"}
        for f in BASE.resolve().glob("audit/vote*.jsonl")
    ]
    assert len(votes) == 2
    for f in ("overlap.json", "overlap2.json"):
        used.update(json.loads((BASE / f).read_text())["bad"])
    return [
        p
        for p in read("input.jsonl")
        if p["id"] in votes[0] and p["id"] in votes[1] and p["id"] not in used
    ]
