"""Build a provisional, release-bound Set C answer audit. Never reads A/B examples."""
import argparse
import collections
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3

import pyarrow.parquet as pq


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(snapshot, manifest, row):
    fields = [snapshot, manifest] + [row[k] for k in ("task", "mode", "uid", "prompt", "truth")]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode()).hexdigest()


def candidate(r, witnesses):
    mode = r["mode"]
    gold = json.loads(r["truth"])
    if mode in ("instruction", "code"):
        w = witnesses.get(r["uid"])
        if w is None:
            return None, "missing_witness"
        require(all(w[k] == r[k] for k in ("task", "mode", "prompt", "truth")), r["uid"])
        return w["witness"], "witness"
    if mode == "tool":
        calls = [{name: {key: values[0] for key, values in args.items()}
                  for name, args in call.items()} for call in gold]
        return json.dumps(calls, ensure_ascii=False), "arguments"
    if mode == "ner":
        return " ".join(gold), "bio"
    if mode == "math":
        return r"\boxed{" + gold[0] + "}", "boxed"
    require(mode in ("label", "choice", "qa", "correction", "summary", "translation",
                     "modernization", "idiom"), mode)
    return gold[0], "reference"


def verify(row, witnesses, score):
    answer, source = candidate(row, witnesses)
    if not answer or not answer.strip():
        return None, source, "missing"
    mode = row["mode"]
    gold = json.loads(row["truth"])
    if mode in ("translation", "summary", "modernization", "idiom"):
        # Comparing a reference to itself cannot establish faithfulness.
        return answer, source, "needs_content_review"
    if mode == "ner":
        previous = "O"
        for tag in gold:
            if tag.startswith("I-") and previous not in ("B-" + tag[2:], tag):
                return answer, source, "invalid_bio"
            previous = tag
    if mode == "instruction" and not gold:
        return answer, source, "empty_constraints"
    if mode == "code" and not gold.strip():
        return answer, source, "empty_tests"
    if score(mode, answer, gold) != 1:
        return answer, source, "score_failed"
    return answer, source, "score_pass"


def selected(path):
    root = path.parent.parent
    info = json.loads(path.with_suffix(".json").read_text())
    base = path.name.removesuffix(".provisional.parquet")
    receipt = json.loads((path.parent / (base + ".json")).read_text())
    snapshot = root / "snapshot.parquet"
    require(receipt["stable"] and root.name == info["snapshot"] == receipt["semantic"]
            == receipt["live_start"] == receipt["live_end"] == digest(snapshot), "snapshot")
    require(info["manifest"] == path.name and digest(path) == info["sha256"]
            and digest(path.parent / (base + ".csv")) == info["report"], "manifest")
    require(info["rows"] == receipt["count"] == pq.ParquetFile(path).metadata.num_rows, "count")
    def entries():
        for batch in pq.ParquetFile(path).iter_batches(4096):
            yield from batch.to_pylist()
    rows = entries()
    match = next(rows, None)
    index = 0
    for batch in pq.ParquetFile(snapshot).iter_batches(4096):
        for r in batch.to_pylist():
            if match and match["snapshot_index"] == index:
                require(not r["flags"] and r["uid"].startswith("C/" + r["task"] + "/")
                        and all(match[k] == r[k] for k in ("uid", "task", "mode", "file", "row")),
                        f"unmatched snapshot row {index}")
                yield r, match, info
                match = next(rows, None)
            index += 1
    require(match is None, "unconsumed manifest")


def build(path, witness_file, dest):
    root = path.parents[3]
    require(path.parent.name == "confidence-history" and path.parents[2].name == "semantic-full",
            "expected a Set C confidence-history manifest")
    reward = root.parent / "reward.py"
    spec = importlib.util.spec_from_file_location("benchmax_reward", reward)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    witnesses = {}
    with witness_file.open() as stream:
        for line in stream:
            w = json.loads(line)
            require(w["uid"].startswith("C/") and w["uid"] not in witnesses, "bad witness ID")
            witnesses[w["uid"]] = w
    with (root / "status.csv").open() as stream:
        quota = {(r["task"], r["mode"]): int(r["target"]) for r in csv.DictReader(stream)}
    require(len(quota) == 446 and sum(quota.values()) == 500354, "quota")
    dest.mkdir()
    tmp = dest / "audit.partial"
    counts = collections.defaultdict(collections.Counter)
    with sqlite3.connect(tmp) as db:
        db.execute("""CREATE TABLE answers(uid TEXT PRIMARY KEY, task, mode, binding TEXT UNIQUE,
                   snapshot_index INTEGER UNIQUE, route, source_file, source_row, origin, answer, status)""")
        db.execute("CREATE TABLE provenance(name TEXT PRIMARY KEY, sha256 TEXT)")
        for n, (r, m, info) in enumerate(selected(path), 1):
            answer, origin, status = verify(r, witnesses, module.score)
            key = identity(info["snapshot"], info["sha256"], r)
            db.execute("INSERT INTO answers VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (r["uid"], r["task"], r["mode"], key, m["snapshot_index"], m["route"],
                        r["file"], r["row"], origin, answer, status))
            counts[r["task"], r["mode"]][status] += 1
            if n % 25000 == 0:
                print(n, flush=True)
        require(n == info["rows"] and counts.keys() <= quota.keys(), "inventory")
        db.executemany("INSERT INTO provenance VALUES(?,?)",
                       [("snapshot", info["snapshot"]), ("manifest", info["sha256"]),
                        ("witnesses", digest(witness_file)), ("reward", digest(reward)),
                        ("isolated", digest(root.parent / "isolated.py")), ("builder", digest(Path(__file__)))])
        statuses = sorted({s for c in counts.values() for s in c})
        with (dest / "coverage.csv").open("x") as stream:
            out = csv.writer(stream)
            out.writerow(["task", "mode", "target", "not_yet_published", *statuses])
            for k, limit in sorted(quota.items()):
                remaining = limit - sum(counts[k].values())
                require(remaining >= 0, k)
                out.writerow([*k, limit, remaining, *(counts[k][s] for s in statuses)])
        print(db.execute("SELECT status,count(*) FROM answers GROUP BY status").fetchall())
    db.close()
    tmp.rename(dest / "provisional.sqlite")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "witnesses", "dest"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    build(args.manifest.resolve(), args.witnesses.resolve(), args.dest)
