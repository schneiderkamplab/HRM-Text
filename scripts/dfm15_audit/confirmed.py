"""Recheck selected answer evidence before reporting dataset-level counts."""

import argparse
import csv
import json
import sqlite3
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from .choice_targets import matches_choice_target
from .manifest import CORPUS, TOKENIZER


def confirmed_counts(audit):
    run = json.loads((audit / "run.json").read_text())
    report = json.loads((audit / "report.json").read_text())
    if not (
        run["phase"] == "complete"
        and run["identity"] == report["identity"]
        and not report["missing_token_ranges"]
        and report["scanned_tokens"] == report["stored_tokens"]
    ):
        raise ValueError("Full audit completion is required before publication")

    tokens = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    tokenizer = Tokenizer.from_file(str(TOKENIZER))

    @lru_cache(maxsize=2048)
    def instruction(start, length):
        return tokenizer.decode(
            tokens[start : start + length].tolist(), skip_special_tokens=False
        )

    counts = Counter()
    db = sqlite3.connect(f"file:{audit / 'evidence.sqlite'}?mode=ro", uri=True)
    try:
        # The primary key of witness starts with item_id. Fetch choice evidence
        # only for items that need independent validation of their option mapping.
        for item_id, suite, task, blob in db.execute(
            """SELECT i.id,i.suite,i.task,i.data FROM item i WHERE i.use='scored'
            AND EXISTS (SELECT 1 FROM witness w WHERE w.item_id=i.id)"""
        ):
            item = json.loads(blob)
            if task == "MMLU":
                valid = db.execute(
                    "SELECT 1 FROM witness WHERE item_id=? AND mapped_choices=1 LIMIT 1",
                    (item_id,),
                ).fetchone()
            elif item.get("choices"):
                valid = any(
                    matches_choice_target(item, instruction(start, length), target)
                    for start, length, target in db.execute(
                        "SELECT inst_start,inst_len,target FROM witness WHERE item_id=?",
                        (item_id,),
                    )
                )
            else:
                valid = True
            if valid:
                counts[suite, task] += 1
    finally:
        db.close()

    with (audit / "coverage.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["use"] == "scored"]
    path = audit / "coverage-confirmed.csv"
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as stream:
        writer = csv.DictWriter(
            stream,
            [
                "suite",
                "task",
                "loaded",
                "expected",
                "candidate_answer_items",
                "verified_selected_answer",
            ],
        )
        writer.writeheader()
        for row in rows:
            count = counts[row["suite"], row["task"]]
            raw = int(row["verified_selected_answer"] or 0)
            if count > raw:
                raise ValueError(
                    f"Confirmed count exceeds candidate count for {row['task']}"
                )
            writer.writerow(
                dict(
                    suite=row["suite"],
                    task=row["task"],
                    loaded=row["loaded"],
                    expected=row["expected"],
                    candidate_answer_items=raw,
                    verified_selected_answer=count,
                )
            )
    tmp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    confirmed_counts(parser.parse_args().audit)
