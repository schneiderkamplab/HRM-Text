"""Cross-check audit evidence against removed bytes and sample the training loader."""

import argparse
import json
import sqlite3

import numpy as np
from tokenizers import Tokenizer

from .build_decontaminated import DEST, Coordinates, save
from .manifest import TOKENIZER, digest
from .removal_impact import AUDIT, eligible_hits


def check_evidence(path):
    intervals = path / "removal-intervals.npy"
    coords = Coordinates(intervals)
    db = sqlite3.connect(
        (AUDIT / "evidence.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )

    def require_deleted(cursor, selected=lambda row: True):
        total = 0
        while block := cursor.fetchmany(16384):
            spans = [(r[0], r[1]) for r in block if selected(r) and r[0] < r[1]]
            if not spans:
                continue
            bounds = np.asarray(spans, dtype=np.uint64)
            j = coords.ends.searchsorted(bounds[:, 0], side="right")
            assert np.all(j < len(coords.ends))
            assert np.all(coords.starts[j] <= bounds[:, 0]) and np.all(
                coords.ends[j] >= bounds[:, 1]
            )
            total += len(spans)
        return total

    counts = {}
    for name, q in {
        "selected_answer_instructions": "SELECT inst_start,inst_start+inst_len FROM witness",
        "selected_answer_responses": "SELECT resp_start,resp_start+resp_len FROM witness",
        "stored_answer_turns": "SELECT example_start,response_stop FROM stored_witness",
        "paired_input_instructions": """SELECT s.inst_start,s.inst_start+s.inst_len FROM paired_input p
          JOIN selection s ON s.span_id=p.span_id AND s.epoch=p.epoch AND s.epoch_row=p.epoch_row AND s.segment='inst'""",
        "paired_input_responses": """SELECT s.resp_start,s.resp_start+s.resp_len FROM paired_input p
          JOIN selection s ON s.span_id=p.span_id AND s.epoch=p.epoch AND s.epoch_row=p.epoch_row AND s.segment='inst'""",
    }.items():
        counts[name] = require_deleted(db.execute(q))
    counts["qualifying_verbatim_field_occurrences"] = require_deleted(
        eligible_hits(db), lambda r: bool(r[2] & 5)
    )
    assert all(counts.values())
    db.close()
    return {
        "intervals_sha256": digest(intervals),
        "checked_original_evidence_spans": counts,
    }


def check_loader(dataset=DEST):
    from dataset_new import V1Dataset, V1DatasetConfig
    from models.common import IGNORE_LABEL_ID

    result = []
    ds_config = {
        "seed": 20261206,
        "dataset_path": str(dataset),
        "batch_max_length": 4096,
        "drop_last_batch": False,
        "target_only": True,
        "rank": 0,
        "num_replicas": 1,
    }
    records = [
        json.loads(line)
        for line in (dataset / "samples.jsonl").read_text().splitlines()
    ]
    tok = Tokenizer.from_file(str(TOKENIZER))
    data = np.load(dataset / "tokens.npy", mmap_mode="r")
    rng = np.random.default_rng(20261206)
    for i in range(3):
        ds = V1Dataset(V1DatasetConfig(**ds_config, routing_categories=(i == 0)))
        ds.set_epoch(i)
        rows = [r for r in records if r["epoch"] == i]
        assert len(rows) == 32
        epoch = dataset / f"epoch_{i}"
        arrays = [
            np.load(epoch / (k + ".npy"), mmap_mode="r")
            for k in ("inst_start", "inst_len", "resp_start", "resp_len")
        ]
        assert [r["row"] for r in rows] == sorted(
            rng.choice(len(arrays[0]), 32, replace=False)
        )
        for r in rows:
            a, b, x, y = [int(v[r["row"]]) for v in arrays]
            assert (b, y) == (r["instruction_tokens"], r["response_tokens"])
            assert r["instruction"] == tok.decode(
                data[a : a + b].tolist(), skip_special_tokens=False
            )
            assert r["response"] == tok.decode(
                data[x : x + y].tolist(), skip_special_tokens=False
            )
        ds.set_start_row_cursor(rows[0]["row"])
        iterator = iter(ds)
        batch, info = next(iterator)
        supervised = int((batch["labels"] != IGNORE_LABEL_ID).sum())
        assert len(batch["inputs"]) == 4096 and supervised > 0
        assert info["resume_info"]["global_row_start"] == rows[0]["row"]
        if i == 0:
            assert len(batch["routing_category"]) == 4096
        result.append(
            {
                "epoch": i,
                "verified_samples": len(rows),
                "loader_batch": info["resume_info"],
                "supervised_tokens": supervised,
            }
        )
        del iterator, ds
    return result


if __name__ == "__main__":
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-only", type=Path)
    args = parser.parse_args()
    if args.evidence_only:
        save(
            args.evidence_only / "evidence-check.json",
            check_evidence(args.evidence_only),
        )
    else:
        pre = DEST / "evidence-check.json"
        evidence = json.loads(pre.read_text()) if pre.exists() else check_evidence(DEST)
        assert evidence["intervals_sha256"] == digest(DEST / "removal-intervals.npy")
        save(
            DEST / "qualification.json",
            {"evidence": evidence, "epochs": check_loader()},
        )
