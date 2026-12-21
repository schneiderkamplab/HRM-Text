"""Rebind reference votes only after verifying identical inputs in both snapshots."""
import argparse
import json
from pathlib import Path

from scripts.benchmax_c_answers import digest, identity, require, selected


def transfer(previous, current, journals, dest):
    votes = {}
    files = {}
    for journal in journals:
        files[str(journal)] = digest(journal)
        with journal.open() as stream:
            for line in stream:
                vote = json.loads(line)
                uid = vote["uid"]
                require(uid not in votes, uid)
                votes[uid] = vote
        require(files[str(journal)] == digest(journal), "journal changed")
    old = {}
    for r, _, meta in selected(previous):
        uid = r["uid"]
        if uid not in votes:
            continue
        v = votes[uid]
        require(uid not in old and v["mode"] == r["mode"] and
                v["binding"] == identity(meta["snapshot"], meta["sha256"], r), uid)
        require(r["mode"] in ("summary", "translation", "modernization", "idiom")
                and r["source"] not in v["reviewers"], uid)
        old[uid] = r
    require(old.keys() == votes.keys(), "missing prior rows")
    unchanged = {}
    for r, _, meta in selected(current):
        uid = r["uid"]
        if uid not in old:
            continue
        require(uid not in unchanged, uid)
        if r != old[uid]:
            continue
        v = votes[uid]
        unchanged[uid] = dict(v, prior_binding=v["binding"],
                              binding=identity(meta["snapshot"], meta["sha256"], r))
    dest.mkdir()
    with (dest / "transferred.jsonl").open("x") as stream:
        for v in unchanged.values():
            print(json.dumps(v, sort_keys=True), file=stream)
    receipt = dict(previous=digest(previous), current=digest(current), sources=files,
                   retained=len(unchanged), excluded=sorted(votes.keys() - unchanged.keys()),
                   output=digest(dest / "transferred.jsonl"))
    (dest / "receipt.json").write_text(json.dumps(receipt, sort_keys=True))
    print("Retained", len(unchanged), "excluded", len(receipt["excluded"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "current", "dest"):
        parser.add_argument(name, type=Path)
    parser.add_argument("journals", type=Path, nargs="+")
    args = parser.parse_args()
    transfer(args.previous, args.current, args.journals, args.dest)
