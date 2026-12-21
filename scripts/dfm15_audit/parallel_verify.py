"""Verify item and span ranges in CPU workers with a single resumable evidence writer."""

import argparse
import fcntl
import json
import multiprocessing
import os
import sqlite3
from pathlib import Path

from .manifest import CORPUS, TOKENIZER, digest
from .store import SCHEMA, selected_decoder, verify_selected_range
from .stored import stored_turn_reader, verify_stored_range

TABLES = {"selected": ("paired_input", "witness"), "stored": ("stored_witness",)}


def read_only(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def initialize(source, proof, phase, corpus, tokenizer):
    global db, dest, reader, mode
    db = read_only(source)
    mode = phase
    dest = sqlite3.connect(":memory:")
    dest.executescript(SCHEMA)
    if mode == "selected":
        reader = selected_decoder(corpus, tokenizer)
    else:
        db.execute(
            "ATTACH DATABASE ? AS proofs", (proof.resolve().as_uri() + "?mode=ro",)
        )
        reader = stored_turn_reader(corpus, tokenizer)


def work(job):
    start, stop, low, high = job
    if mode == "selected":
        verify_selected_range(db, dest, reader, start, stop, low, high)
    else:
        verify_stored_range(
            db, dest, reader, start, stop, low, high, separate_proofs=True
        )
    records = {}
    with dest:
        for table in TABLES[mode]:
            records[table] = dest.execute(f"SELECT * FROM {table}").fetchall()
            dest.execute(f"DELETE FROM {table}")
    return job, records


def ranges(db):
    last = db.execute("SELECT max(id)+1 FROM span").fetchone()[0] or 1
    n = db.execute("SELECT count(*) FROM item").fetchone()[0]
    sizes = dict(
        db.execute(
            "SELECT group_id,count(*) FROM occurrence INDEXED BY occurrence_group GROUP BY group_id"
        )
    )
    loads = [0] * n
    for item, group in db.execute("SELECT item_id,group_id FROM field WHERE verify=1"):
        loads[item] += sizes.get(group, 0)
    jobs = []
    start = load = 0
    for i, size in enumerate(loads):
        if i > start and (i - start >= 500 or load + size > 16000):
            jobs.append((load, (start, i, 0, last)))
            load = 0
            start = i
        if size > 16000:
            width = max(65536, last // max(2, size // 6000))
            for low in range(0, last, width):
                jobs.append((min(size, width), (i, i + 1, low, min(last, low + width))))
            start = i + 1
        else:
            load += size
    if start < n:
        jobs.append((load, (start, n, 0, last)))
    return [j for _, j in sorted(jobs, reverse=True)]


def merge_results(dest, phase, pending, workers, initargs):
    with multiprocessing.get_context("spawn").Pool(
        workers, initialize, initargs
    ) as pool:
        for job, records in pool.imap_unordered(work, pending, chunksize=1):
            with dest:
                for table, rows in records.items():
                    if rows:
                        placeholders = ",".join("?" for _ in rows[0])
                        dest.executemany(
                            f"INSERT INTO {table} VALUES ({placeholders})", rows
                        )
                dest.execute("INSERT INTO jobs VALUES (?,?,?,?,?)", (phase, *job))


def run(audit, workers):
    source = audit / "evidence.sqlite"
    proof = audit / "parallel-verification.sqlite"
    signature = {
        name: digest(Path(__file__).with_name(name))
        for name in (
            "parallel_verify.py",
            "store.py",
            "review.py",
            "choice_targets.py",
            "stored.py",
        )
    }
    with read_only(source) as src:
        assert src.execute("SELECT 1 FROM completed WHERE step='epoch join'").fetchone()
        signature["source"] = src.execute(
            "SELECT value FROM meta WHERE name='identity'"
        ).fetchone()[0]
        jobs = ranges(src)
    db = sqlite3.connect(proof)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    db.execute(
        "CREATE TABLE IF NOT EXISTS jobs(phase,start,stop,low,high,PRIMARY KEY(phase,start,stop,low,high)) WITHOUT ROWID"
    )
    with db:
        db.execute(
            "INSERT OR IGNORE INTO meta VALUES ('signature',?)",
            (json.dumps(signature, sort_keys=True),),
        )
        if (
            json.loads(
                db.execute("SELECT value FROM meta WHERE name='signature'").fetchone()[
                    0
                ]
            )
            != signature
        ):
            raise ValueError(
                "Verification database has a different input or verifier signature"
            )
    for phase in TABLES:
        done = set(
            db.execute("SELECT start,stop,low,high FROM jobs WHERE phase=?", (phase,))
        )
        pending = [j for j in jobs if j not in done]
        print(
            f"{phase}: {len(pending)}/{len(jobs)} ranges pending, {workers} workers",
            flush=True,
        )
        if pending:
            merge_results(
                db, phase, pending, workers, (source, proof, phase, CORPUS, TOKENIZER)
            )
        with db:
            db.execute("INSERT OR IGNORE INTO completed VALUES (?)", (phase,))
    db.close()


def install(db, audit):
    if db.execute(
        "SELECT 1 FROM completed WHERE step='parallel verification'"
    ).fetchone():
        return
    db.execute(
        "ATTACH DATABASE ? AS proofs",
        ((audit / "parallel-verification.sqlite").resolve().as_uri() + "?mode=ro",),
    )
    try:
        if set(db.execute("SELECT step FROM proofs.completed")) != {
            ("selected",),
            ("stored",),
        }:
            raise ValueError("Both verification passes must finish before installation")
        with db:
            for tables in TABLES.values():
                for table in tables:
                    db.execute(
                        f"CREATE TABLE IF NOT EXISTS prior_{table} AS SELECT * FROM {table}"
                    )
                    db.execute(f"DELETE FROM {table}")
                    db.execute(f"INSERT INTO {table} SELECT * FROM proofs.{table}")
            db.executemany(
                "INSERT OR IGNORE INTO completed VALUES (?)",
                [("answer evidence",), ("stored answers",), ("parallel verification",)],
            )
    finally:
        db.execute("DETACH DATABASE proofs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--workers", type=int, required=True)
    args = parser.parse_args()
    if not 1 <= args.workers <= len(os.sched_getaffinity(0)):
        parser.error("Worker count must fit available CPUs")
    with (args.audit / "parallel-verification.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.audit, args.workers)
