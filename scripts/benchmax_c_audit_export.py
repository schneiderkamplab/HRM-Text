"""Publish an audit inventory, never a training export, including manual holds."""
import csv
import json
from pathlib import Path
import sqlite3
import argparse
from collections import Counter
from contextlib import closing

from scripts.benchmax_c_answers import digest, require


def export(bank, decisions, dest):
    decisions_hash = digest(decisions)
    with decisions.open() as stream:
        index = {}
        for r in csv.DictReader(stream):
            require(r["uid"] not in index, "duplicate decision")
            index[r["uid"]] = r
    dest.mkdir()
    temp = dest / "inventory.partial"
    counts = Counter()
    with closing(sqlite3.connect(bank.resolve().as_uri() + "?mode=ro", uri=True)) as db, temp.open("x") as stream:
        provenance = dict(db.execute("SELECT name, sha256 FROM provenance"))
        out = csv.writer(stream)
        out.writerow(["uid", "task", "mode", "binding", "status"])
        for uid, task, mode, key, status in db.execute(
                "SELECT uid,task,mode,binding,status FROM answers ORDER BY snapshot_index"):
            if status == "needs_content_review":
                vote = index.pop(uid)
                require(key == vote["binding"], uid)
                dual, manual = vote["decision"], vote["manual"]
                require(dual in ("dual_pass", "retry", "hold") and manual in ("", "True", "False"), uid)
                if dual == "hold" or manual == "False":
                    status = "hold"
                elif dual == "retry":
                    status = "retry"
                else:
                    status = "candidate" if manual == "True" else "manual_pending"
                require(status == vote["status"], uid)
            else:
                require(status == "score_pass", uid)
            counts[status] += 1
            out.writerow([uid, task, mode, key, status])
    require(not index and digest(decisions) == decisions_hash, "unmatched or changing decisions")
    output = dest / "inventory.csv"
    temp.rename(output)
    receipt = dict(scope="provisional audit only", bank=digest(bank), decisions=decisions_hash,
                   inventory=digest(output), counts=counts, provenance=provenance)
    (dest / "receipt.json").write_text(json.dumps(receipt, sort_keys=True))
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "decisions", "dest"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    export(args.bank, args.decisions, args.dest)
