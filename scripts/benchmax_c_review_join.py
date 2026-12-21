"""Reconcile independent reference judgments with an immutable answer audit."""
import argparse
import collections
import csv
import json
from pathlib import Path
import sqlite3

from scripts.benchmax_c_answers import digest, require, selected

MODELS = {"gemma-4-31b", "gemma-4-26b-a4b"}


def check_reviewers(record, author):
    reviewers = record["reviewers"]
    expected = MODELS
    if author in MODELS:
        expected = (MODELS - {author}) | {"odin-2-large"}
        require(record.get("author") == author, record["uid"])
    require(len(reviewers) == 2 and set(reviewers) == expected
            and author not in reviewers, record["uid"])


def fallback_decision(previous, replacement, author):
    uid = previous["uid"]
    require(all(previous[k] == replacement[k] for k in ("uid", "mode", "binding")), uid)
    require(previous["mode"] == "summary" and author and author not in MODELS | {"odin-2-large"}, uid)
    require(replacement["author"] == "original", uid)
    check_reviewers(previous, author)
    require(previous["decisions"].count("invalid") == 1, uid)
    valid = 1 - previous["decisions"].index("invalid")
    require(replacement["reviewers"] == [previous["reviewers"][valid], "odin-2-large"], uid)
    decisions = replacement["decisions"]
    require(len(decisions) == 2 and decisions[0] == previous["decisions"][valid]
            and decisions[1] in ("accept", "reject", "invalid"), uid)
    return "hold" if "reject" in decisions else "retry" if "invalid" in decisions else "dual_pass"


def reconcile(bank, journals, output, manifest=None, editors=None, fallback=None):
    output.mkdir()
    with sqlite3.connect(bank.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = {uid: (task, mode, binding) for uid, task, mode, binding in db.execute(
            "SELECT uid, task, mode, binding FROM answers WHERE status='needs_content_review'")}
        provenance = dict(db.execute("SELECT name, sha256 FROM provenance"))
    db.close()
    authors = {}
    edited_tasks = {"dfm/govreport", "dfm/nordjyllandnews", "dfm/wmt24pp_en_da"}
    expected = {uid for uid, (task, _, _) in rows.items() if task in edited_tasks}
    require(not expected or (manifest and editors), "answer author ledger and manifest required")
    ledger = json.loads(editors.read_text()) if editors else {}
    require(ledger.keys() == expected, "incomplete answer author ledger")
    if editors:
        provenance["editor_ledger"] = digest(editors)
    if manifest is not None:
        require(digest(manifest) == provenance["manifest"], "wrong manifest")
        for row, _, info in selected(manifest):
            if row["uid"] in rows:
                require(info["snapshot"] == provenance["snapshot"], "wrong snapshot")
                uid = row["uid"]
                author = row["source"]
                if uid in ledger:
                    entry = ledger[uid]
                    require(entry["binding"] == rows[uid][2], uid)
                    require(entry["author"] in MODELS | {"assistant", "original", "parallel-source"}, uid)
                    if row["mode"] == "translation":
                        # Exclude the original translator even after human or assistant edits.
                        author = entry["translator"]
                        require(author in MODELS | {"assistant", "parallel-source"}, uid)
                        require(entry["author"] in {author, "assistant"}, uid)
                    elif entry["author"] != "original":
                        author = entry["author"]
                authors[uid] = author
        require(authors.keys() == rows.keys(), "missing source provenance")
    votes = {}
    invalid = {}
    hashes = {}
    for journal in journals:
        hashes[str(journal)] = digest(journal)
        with journal.open() as stream:
            for line in stream:
                r = json.loads(line)
                uid = r["uid"]
                require(uid in rows and uid not in votes, uid)
                task, mode, binding = rows[uid]
                require(mode == r["mode"] and binding == r["binding"], uid)
                require(manifest is not None or "author" not in r, "author requires manifest")
                check_reviewers(r, authors.get(uid))
                decisions = r["decisions"]
                require(len(decisions) == 2 and set(decisions) <= {"accept", "reject", "invalid"}, uid)
                if "invalid" in decisions:
                    invalid[uid] = r
                votes[uid] = ("retry" if "invalid" in decisions else
                              "dual_pass" if decisions == ["accept"] * 2 else "hold")
        require(hashes[str(journal)] == digest(journal), "journal changed during merge")
    if fallback:
        require(manifest is not None, "fallback requires verified authorship")
        hashes[str(fallback)] = digest(fallback)
        with fallback.open() as stream:
            for line in stream:
                replacement = json.loads(line)
                uid = replacement["uid"]
                require(uid in invalid, uid)
                votes[uid] = fallback_decision(invalid.pop(uid), replacement, authors[uid])
        require(hashes[str(fallback)] == digest(fallback), "fallback changed during merge")
    counts = collections.Counter()
    with (output / "review.csv").open("x") as stream:
        writer = csv.writer(stream)
        writer.writerow(["uid", "task", "mode", "binding", "decision"])
        for uid, row in rows.items():
            decision = votes.get(uid, "unreviewed")
            counts[decision] += 1
            writer.writerow([uid, *row, decision])
    (output / "receipt.json").write_text(json.dumps(dict(
        counts=counts, provenance=provenance, journals=hashes,
        review=digest(output / "review.csv")), sort_keys=True))
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("journals", type=Path, nargs="+")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--editors", type=Path)
    parser.add_argument("--fallback", type=Path)
    args = parser.parse_args()
    reconcile(args.bank, args.journals, args.output, args.manifest, args.editors, args.fallback)
