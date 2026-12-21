"""Publish compact partitions as a filterable SQLite evidence table."""

import argparse
import csv
import hashlib
import json
import os
import sqlite3
from functools import lru_cache
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from .manifest import CORPUS, TOKENIZER, digest
from .review import assess
from .scan import field_group, normalize
from .stored import verify_stored

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS item (id INTEGER PRIMARY KEY, suite TEXT, task TEXT, use TEXT,
    benchmark_id TEXT, language TEXT, split TEXT, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS field_group (id INTEGER PRIMARY KEY, key TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS field (group_id INTEGER, item_id INTEGER, field TEXT, raw_hash BLOB,
    verify INTEGER, PRIMARY KEY(group_id,item_id,field)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS span (id INTEGER PRIMARY KEY, start INTEGER, stop INTEGER,
    UNIQUE(start,stop));
CREATE TABLE IF NOT EXISTS occurrence (span_id INTEGER, group_id INTEGER, method TEXT,
    raw_hash BLOB, role TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS partition (start INTEGER PRIMARY KEY, stop INTEGER, sha256 TEXT);
CREATE TABLE IF NOT EXISTS selection (span_id INTEGER, epoch INTEGER, epoch_row INTEGER,
    segment TEXT, overlap TEXT, inst_start INTEGER, inst_len INTEGER, resp_start INTEGER, resp_len INTEGER);
CREATE TABLE IF NOT EXISTS completed (step TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS stored_witness (item_id INTEGER,span_id INTEGER,example_start INTEGER,
    response_start INTEGER,response_stop INTEGER,role TEXT,reply TEXT,
    PRIMARY KEY(item_id,span_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS paired_input (item_id INTEGER, span_id INTEGER, epoch INTEGER,
    epoch_row INTEGER, relation TEXT, answer_in_context INTEGER,
    PRIMARY KEY(item_id,span_id,relation)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS witness (item_id INTEGER, span_id INTEGER, epoch INTEGER, epoch_row INTEGER,
    inst_start INTEGER, inst_len INTEGER, resp_start INTEGER, resp_len INTEGER,
    visible_fields TEXT, mapped_choices INTEGER, target TEXT, PRIMARY KEY(item_id,span_id)) WITHOUT ROWID;
"""


def complete(db, step):
    return (
        db.execute("SELECT 1 FROM completed WHERE step=?", (step,)).fetchone()
        is not None
    )


def mark(db, step):
    db.execute("INSERT INTO completed VALUES (?)", (step,))


def load_manifest(db, path):
    if complete(db, "manifest"):
        return
    groups = {}
    with db, path.open() as stream:
        for index, row in enumerate(map(json.loads, stream)):
            db.execute(
                "INSERT INTO item VALUES (?,?,?,?,?,?,?,?)",
                (
                    index,
                    row["suite"],
                    row["task"],
                    row["use"],
                    row["id"],
                    row.get("language"),
                    row.get("split"),
                    json.dumps(row, ensure_ascii=False),
                ),
            )
            fields = list(row["fields"])
            if row["task"] == "MMLU":
                fields.append("choices")
            for name in fields:
                key = field_group(row, name)
                if key not in groups:
                    groups[key] = len(groups)
                    db.execute(
                        "INSERT INTO field_group VALUES (?,?)", (groups[key], key)
                    )
                raw = row["fields"].get(name, "")
                # Very short isolated labels remain in the evidence table for review.
                verify = name in {"question", "sentence", "prompt", "text"} and (
                    len(raw.strip()) > 8 or row["task"] == "MMLU"
                )
                db.execute(
                    "INSERT INTO field VALUES (?,?,?,?,?)",
                    (
                        groups[key],
                        index,
                        name,
                        hashlib.sha256(raw.encode()).digest(),
                        verify,
                    ),
                )
        mark(db, "manifest")


def ingest(db, folder, identity, total):
    receipts = sorted(
        (json.loads(p.read_text()) for p in folder.glob("*.json")),
        key=lambda r: r["start"],
    )
    if not receipts:
        raise ValueError("no finished partitions")
    group_ids = dict(db.execute("SELECT key,id FROM field_group"))
    cursor = 0
    gaps = []
    for r in receipts:
        start, stop = r["start"], r["end"]
        if r["identity"] != identity or not cursor <= start < stop <= total:
            raise ValueError(f"invalid or overlapping interval {start}:{stop}")
        if cursor < start:
            gaps.append([cursor, start])
        cursor = stop
        path = folder / f"{start}-{stop}.jsonl"
        if digest(path) != r["sha256"]:
            raise ValueError(f"checksum mismatch at {path}")
        prior = db.execute(
            "SELECT stop,sha256 FROM partition WHERE start=?", (start,)
        ).fetchone()
        if prior:
            if prior != (stop, r["sha256"]):
                raise ValueError(f"changed partition {path}")
            continue
        if complete(db, "spans frozen"):
            raise ValueError("new intervals require a new report database")
        with path.open() as stream:
            records = list(map(json.loads, stream))
        records.sort(
            key=lambda hit: (
                hit["token_start"],
                hit["token_end"],
                hit["group_key"],
                hit["method"],
                hit["raw_sha256"],
            )
        )
        if len(records) != r["hits"]:
            raise ValueError(f"partition row count differs at {path}")
        spans = sorted({(x["token_start"], x["token_end"]) for x in records})
        if any(not start <= a < stop or not a < b <= total for a, b in spans):
            raise ValueError(f"hit outside owner interval at {path}")
        with db:
            db.executemany("INSERT INTO span(start,stop) VALUES (?,?)", spans)
            ids = {
                (a, b): i
                for i, a, b in db.execute(
                    "SELECT id,start,stop FROM span WHERE start>=? AND start<?",
                    (start, stop),
                )
            }
            db.executemany(
                "INSERT INTO occurrence VALUES (?,?,?,?,?,?)",
                (
                    (
                        ids[x["token_start"], x["token_end"]],
                        group_ids[x["group_key"]],
                        x["method"],
                        bytes.fromhex(x["raw_sha256"]),
                        x["role"],
                        x["source"],
                    )
                    for x in records
                ),
            )
            db.execute(
                "INSERT INTO partition VALUES (?,?,?)", (start, stop, r["sha256"])
            )
    if cursor < total:
        gaps.append([cursor, total])
    with db:
        if not complete(db, "spans frozen"):
            mark(db, "spans frozen")
    return gaps


def selection_batches(left, right, starts, ends, prefix_ends):
    # Prefix maxima also handle nested spans and repeated starts.
    first = prefix_ends.searchsorted(left, side="right")
    stop = starts.searchsorted(right)
    count = np.maximum(0, stop - first)
    count[right <= left] = 0
    total = int(count.sum())
    if not total:
        return
    if total > 1_000_000 and len(left) > 1:
        mid = len(left) // 2
        yield from selection_batches(left[:mid], right[:mid], starts, ends, prefix_ends)
        for ix, js in selection_batches(
            left[mid:], right[mid:], starts, ends, prefix_ends
        ):
            yield ix + mid, js
        return
    ix = np.repeat(np.arange(len(left)), count)
    offsets = count.cumsum() - count
    js = first[ix] + np.arange(total) - offsets[ix]
    mask = ends[js] > left[ix]
    yield ix[mask], js[mask]


def join_epochs(db, corpus):
    if complete(db, "epoch join"):
        return
    spans = np.fromiter(
        db.execute("SELECT id,start,stop FROM span ORDER BY start,stop"),
        dtype=[("id", "i8"), ("start", "i8"), ("stop", "i8")],
    )
    ids, starts, ends = [
        np.ascontiguousarray(spans[k]) for k in ("id", "start", "stop")
    ]
    del spans
    prefix_ends = np.maximum.accumulate(ends)
    for folder in sorted(corpus.glob("epoch_*")):
        epoch = int(folder.name.rsplit("_", 1)[1])
        arrays = [
            np.load(folder / f"{s}_{k}.npy", mmap_mode="r")
            for s in ("inst", "resp")
            for k in ("start", "len")
        ]
        if len({len(a) for a in arrays}) != 1:
            raise ValueError(f"inconsistent index lengths at {folder}")
        for base in range(0, len(arrays[0]), 2**19):
            step = f"join/{epoch}/{base}"
            if complete(db, step):
                continue
            block = [a[base : base + 2**19] for a in arrays]
            with db:
                for j, seg in [(0, "inst"), (2, "resp")]:
                    left = block[j]
                    right = left + block[j + 1]
                    for ix, js in selection_batches(
                        left, right, starts, ends, prefix_ends
                    ):
                        full = (left[ix] <= starts[js]) & (right[ix] >= ends[js])
                        cols = [
                            ids[js].tolist(),
                            (base + ix).tolist(),
                            full.tolist(),
                            *[v[ix].tolist() for v in block],
                        ]
                        db.executemany(
                            "INSERT INTO selection VALUES (?,?,?,?,?,?,?,?,?)",
                            (
                                (
                                    span,
                                    epoch,
                                    row,
                                    seg,
                                    "full" if contained else "partial",
                                    a,
                                    b,
                                    c,
                                    d,
                                )
                                for span, row, contained, a, b, c, d in zip(*cols)
                            ),
                        )
                mark(db, step)
    with db:
        db.execute(
            "CREATE INDEX IF NOT EXISTS selection_span ON selection(span_id,segment,overlap)"
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS occurrence_group ON occurrence(group_id,span_id)"
        )
        db.execute("CREATE INDEX IF NOT EXISTS field_item ON field(item_id,verify)")
        db.execute(
            "CREATE TABLE exposure AS SELECT span_id,count(*) AS selections,"
            "sum(overlap='full') AS full_selections FROM selection GROUP BY span_id"
        )
        db.execute("CREATE UNIQUE INDEX exposure_span ON exposure(span_id)")
        mark(db, "epoch join")


def selected_decoder(corpus, tokenizer_path):
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    tokens = np.load(corpus / "tokens.npy", mmap_mode="r")

    @lru_cache(maxsize=2048)
    def decode(start, length):
        return tokenizer.decode(
            tokens[start : start + length].tolist(), skip_special_tokens=False
        )

    return decode


def verify_selected_range(db, out, decode, base, stop, span_start, span_stop):
    query = """
    SELECT DISTINCT o.span_id,s.epoch,s.epoch_row,s.inst_start,s.inst_len,s.resp_start,s.resp_len
    FROM field f JOIN occurrence o ON o.group_id=f.group_id JOIN selection s ON s.span_id=o.span_id
    WHERE f.item_id=? AND o.span_id>=? AND o.span_id<? AND f.verify=1 AND o.method='text' AND s.segment='inst' AND s.overlap='full'
    """
    for item_id, blob in db.execute(
        "SELECT id,data FROM item WHERE id>=? AND id<?", (base, stop)
    ):
        item = json.loads(blob)
        if not item["answers"]:
            continue
        required = set(item["fields"]) - {"paired_variant", "correction"}
        witnessed = set()
        for span, epoch, row, a, b, c, d in db.execute(
            query, (item_id, span_start, span_stop)
        ):
            if span in witnessed:
                continue
            target = decode(c, d)
            fields, choices, answer = assess(item, decode(a, b), target)
            relation = None
            if choices:
                relation = (
                    "stem and mapped choices"
                    if "question" in fields
                    else "mapped choices"
                )
            elif "context" in fields and "question" in fields:
                relation = "question and passage"
            elif item.get("pair_id") and "sentence" in fields:
                other = item["fields"].get("paired_variant")
                if other and normalize(other) in normalize(decode(a, b) + " " + target):
                    relation = "both variants"
            if relation:
                context = normalize(item["fields"].get("context", ""))
                natural = any(
                    normalize(v) in context
                    for v in item["answers"]
                    if isinstance(v, str) and v.strip()
                )
                out.execute(
                    "INSERT OR IGNORE INTO paired_input VALUES (?,?,?,?,?,?)",
                    (item_id, span, epoch, row, relation, natural),
                )
            if (
                answer
                and required.issubset(fields)
                and (item["task"] != "MMLU" or choices)
            ):
                out.execute(
                    "INSERT INTO witness VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        item_id,
                        span,
                        epoch,
                        row,
                        a,
                        b,
                        c,
                        d,
                        json.dumps(fields),
                        choices,
                        target,
                    ),
                )
                witnessed.add(span)


def verify(db, corpus, tokenizer_path):
    if complete(db, "answer evidence"):
        return
    decode = selected_decoder(corpus, tokenizer_path)
    for base in range(0, db.execute("SELECT count(*) FROM item").fetchone()[0], 1000):
        step = f"verify/{base}"
        if complete(db, step):
            continue
        with db:
            verify_selected_range(db, db, decode, base, base + 1000, 0, 2**63 - 1)
            mark(db, step)
    with db:
        mark(db, "answer evidence")


def publish(db, audit, total, gaps, identity):
    db.executescript("""
    DROP VIEW IF EXISTS selected_matches;
    DROP VIEW IF EXISTS matches;
    CREATE VIEW matches AS
    SELECT i.suite,i.task,i.use,i.benchmark_id,i.split,i.language,f.field,
      CASE WHEN o.method='text' THEN CASE WHEN f.raw_hash=o.raw_hash THEN 'verbatim' ELSE 'normalized' END
           ELSE o.method END AS method, o.source,p.start AS token_start,p.stop AS token_end,o.role,
      coalesce(e.selections,0) AS selection_count,
      CASE WHEN e.full_selections>0 THEN 'fully selected' WHEN e.selections>0 THEN 'partially selected'
           ELSE 'backing only' END AS exposure,
      CASE WHEN w.item_id IS NULL THEN 'candidate' ELSE 'verified selected answer' END AS review_status,
      CASE WHEN w.item_id IS NOT NULL THEN 'expected answer in selected target'
           WHEN sw.item_id IS NOT NULL THEN 'expected answer in stored assistant turn'
           ELSE 'unverified' END AS answer_evidence,
      sw.role AS stored_assistant_role,sw.response_start AS stored_turn_start,sw.response_stop AS stored_turn_end,
      w.epoch AS witness_epoch,w.epoch_row AS witness_row,w.target AS selected_target,p.id AS span_id,i.id AS item_id
    FROM occurrence o JOIN span p ON o.span_id=p.id JOIN field f USING(group_id) JOIN item i ON i.id=f.item_id
    LEFT JOIN exposure e ON e.span_id=p.id LEFT JOIN witness w ON w.item_id=i.id AND w.span_id=p.id
    LEFT JOIN stored_witness sw ON sw.item_id=i.id AND sw.span_id=p.id;
    """)
    db.executescript("""
      CREATE VIEW IF NOT EXISTS selected_matches AS
      SELECT m.*,s.epoch,s.epoch_row,s.segment,s.overlap,
             CASE WHEN s.segment='resp' THEN 'target'
                  WHEN m.role IN ('model','assistant') THEN 'assistant_history' ELSE m.role END AS selected_role
      FROM matches m JOIN selection s USING(span_id);
      CREATE INDEX IF NOT EXISTS item_scope ON item(suite,task,use);
    """)
    coverage = json.loads((audit / "coverage.json").read_text())
    scanned = total - sum(b - a for a, b in gaps)
    # Count affected items via field groups before expanding any one-to-many associations.
    db.executescript("""
      DROP TABLE IF EXISTS temp.group_summary;
      CREATE TEMP TABLE group_summary AS
      SELECT group_id,max(method='text') AS strict,max(method='near') AS near,
             max(method='choice_set') AS choices,
             max(method='text' AND coalesce(full_selections,0)>0) AS selected_strict
      FROM occurrence LEFT JOIN exposure USING(span_id) GROUP BY group_id;
      CREATE UNIQUE INDEX temp.by_group ON group_summary(group_id);
      DROP TABLE IF EXISTS temp.verbatim_variant;
      CREATE TEMP TABLE verbatim_variant AS
      SELECT DISTINCT group_id,raw_hash FROM occurrence WHERE method='text';
      CREATE UNIQUE INDEX temp.by_variant ON verbatim_variant(group_id,raw_hash);
    """)
    totals = db.execute("""
      WITH examined AS (
        SELECT i.id,i.suite,i.task,i.use,f.field, g.strict,g.near,g.choices,g.selected_strict,
               g.group_id IS NOT NULL AS hit, v.group_id IS NOT NULL AS verbatim,
               f.field IN ('question','sentence','prompt','text') AS query_field,
               f.field IN ('context','passage') AS context_field
        FROM item i JOIN field f ON i.id=f.item_id LEFT JOIN group_summary g USING(group_id)
        LEFT JOIN verbatim_variant v ON v.group_id=f.group_id AND v.raw_hash=f.raw_hash
      ), affected AS (
        SELECT id,suite,task,use,max(hit) AS hit,max(coalesce(strict,0) AND query_field) AS query,
          max(coalesce(strict,0) AND context_field) AS context,
          max(verbatim AND query_field) AS verbatim_query,max(coalesce(near,0) AND query_field) AS near_query,
          max(coalesce(selected_strict,0) AND query_field) AS selected_query,
          max(coalesce(choices,0)) AS choices,
          EXISTS(SELECT 1 FROM witness w WHERE w.item_id=e.id) AS answer,
          EXISTS(SELECT 1 FROM stored_witness sw WHERE sw.item_id=e.id) AS stored
        FROM examined e GROUP BY id
      )
      SELECT suite,task,use,count(*),sum(hit),sum(query),sum(context AND NOT query),sum(answer),
             sum(verbatim_query),sum(query AND NOT verbatim_query),sum(near_query AND NOT query),
             sum(selected_query),sum(choices AND NOT query),sum(answer OR stored)
      FROM affected GROUP BY suite,task,use
    """)
    revision_counts = {
        (suite, task, use): known for suite, task, use, known in db.execute("""
        SELECT suite,task,use,count(json_extract(data,'$.revision')) FROM item GROUP BY suite,task,use
    """)
    }
    records = []
    for (
        suite,
        task,
        use,
        loaded,
        hits,
        query,
        context,
        answer,
        verbatim,
        normalized_only,
        near_only,
        selected_query,
        choices_only,
        stored_answers,
    ) in totals:
        physical_spans, selected_spans, selections = db.execute(
            """
            WITH groups AS (SELECT DISTINCT group_id FROM item i JOIN field f ON i.id=f.item_id
                            WHERE i.suite=? AND i.task=? AND i.use=?),
                 spans AS (SELECT DISTINCT span_id FROM groups JOIN occurrence USING(group_id))
            SELECT count(*),coalesce(sum(e.full_selections>0),0),coalesce(sum(e.selections),0)
            FROM spans s LEFT JOIN exposure e USING(span_id)
            """,
            (suite, task, use),
        ).fetchone()
        reasons = coverage[suite + "/" + task]["gaps"]
        unknown = sum("has empty or unverified prompt" in r for r in reasons)
        expected = loaded + unknown if len(reasons) == unknown else None
        records.append(
            {
                "suite": suite,
                "task": task,
                "use": use,
                "expected": expected,
                "upstream_revision_recorded": revision_counts[suite, task, use],
                "loaded": loaded,
                "searched": loaded if not gaps else None,
                "matched": hits,
                "distinct_physical_spans": physical_spans,
                "fully_selected_spans": selected_spans,
                "selection_overlaps": selections,
                "question_overlap": query,
                "question_verbatim": verbatim,
                "question_normalized_only": normalized_only,
                "question_near_only": near_only,
                "question_fully_selected": selected_query,
                "choices_without_strict_question": choices_only,
                "verified_stored_answer": stored_answers,
                "context_only": context,
                "verified_selected_answer": answer,
                "unresolved": unknown if expected else None,
                "question_fraction": (
                    query / expected if expected and not gaps else None
                ),
                "context_only_fraction": (
                    context / expected if expected and not gaps else None
                ),
                "answer_fraction": answer / expected if expected and not gaps else None,
                "gaps": " | ".join(reasons),
            }
        )
    remaining = set(coverage) - {r["suite"] + "/" + r["task"] for r in records}
    for key in sorted(remaining):
        suite, task = key.split("/", 1)
        records.append(
            {
                "suite": suite,
                "task": task,
                "use": "scored",
                "loaded": 0,
                "searched": 0,
                "gaps": " | ".join(coverage[key]["gaps"]),
            }
        )
    path = audit / "coverage.csv"
    with path.with_suffix(".tmp").open("w") as stream:
        writer = csv.DictWriter(stream, list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    path.with_suffix(".tmp").replace(path)
    report = {
        "identity": identity,
        "stored_tokens": total,
        "scanned_tokens": scanned,
        "missing_token_ranges": gaps,
        "distinct_physical_spans": db.execute("SELECT count(*) FROM span").fetchone()[
            0
        ],
        "physical_field_matches": db.execute(
            "SELECT count(*) FROM occurrence"
        ).fetchone()[0],
        "evidence_database": "evidence.sqlite",
        "evidence_view": "matches",
        "tasks": coverage,
    }
    path = audit / "report.json"
    path.with_suffix(".tmp").write_text(json.dumps(report, indent=2))
    path.with_suffix(".tmp").replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("identity")
    args = parser.parse_args()
    audit = args.audit
    db = sqlite3.connect(audit / "evidence.sqlite")
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=NORMAL")
        db.execute("PRAGMA temp_store=FILE")
        db.executescript(SCHEMA)
        with db:
            db.execute(
                "INSERT OR IGNORE INTO meta VALUES ('identity',?)", (args.identity,)
            )
            if (
                db.execute("SELECT value FROM meta WHERE name='identity'").fetchone()[0]
                != args.identity
            ):
                raise ValueError("database belongs to another audit identity")
        load_manifest(db, audit / "items.jsonl")
        total = len(np.load(CORPUS / "tokens.npy", mmap_mode="r"))
        gaps = ingest(db, audit / "partitions" / args.identity, args.identity, total)
        join_epochs(db, CORPUS)
        workers = int(os.environ.get("DFM15_AUDIT_VERIFY_WORKERS", "1"))
        if workers > 1:
            from .parallel_verify import install, run

            run(audit, workers)
            install(db, audit)
        else:
            verify(db, CORPUS, TOKENIZER)
            verify_stored(db, CORPUS, TOKENIZER)
        publish(db, audit, total, gaps, args.identity)
    finally:
        db.close()


if __name__ == "__main__":
    main()
