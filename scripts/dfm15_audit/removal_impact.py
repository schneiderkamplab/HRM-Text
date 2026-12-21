"""Measure incremental whole-example removal for verbatim passages and long prompts."""

import bisect
import collections
import concurrent.futures
import json
import re
import sqlite3
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from .manifest import CORPUS, RANGES, TOKENIZER

AUDIT = Path("outputs/dfm15-contamination-registry")
THRESHOLDS = (12, 20, 32)
WORD = re.compile(r"[^\W_]+", re.UNICODE)


def eligible_hits(db):
    keys = {}
    kinds = {}
    editions = json.loads((AUDIT / "editions.json").read_text())
    for files in editions["receipts"].values():
        for path in files:
            if path.endswith("/euroeval_benchmark_results.jsonl"):
                details = (
                    json.loads(Path(path).read_text())
                    .get("eval_library", {})
                    .get("additional_details", {})
                )
                if "dataset" in details:
                    kinds[details["dataset"]] = details["task"]
    for group, raw, field, blob in db.execute("""
        SELECT f.group_id,f.raw_hash,f.field,i.data FROM field f JOIN item i ON i.id=f.item_id
        WHERE f.field IN ('context','passage','question','prompt','text')"""):
        item = json.loads(blob)
        kind = kinds.get(item["task"]) if item["suite"] == "euroeval" else None
        if field in {"context", "passage"} or (
            field == "text" and kind in {"summarization", "reading-comprehension"}
        ):
            bits = 1
        else:
            if field == "text" and kind not in {
                "instruction-following",
                "knowledge",
                "common-sense-reasoning",
                "tool-calling",
            }:
                continue
            words = WORD.findall(item["fields"][field].casefold())
            if len(set(words)) < 8:
                continue
            bits = sum(
                1 << (i + 1) for i, t in enumerate(THRESHOLDS) if len(words) >= t
            )
        if bits:
            keys[group, raw] = keys.get((group, raw), 0) | bits
    db.execute("CREATE TEMP TABLE eligible(g,h,b, PRIMARY KEY(g,h)) WITHOUT ROWID")
    db.executemany(
        "INSERT INTO eligible VALUES (?,?,?)", ((g, h, b) for (g, h), b in keys.items())
    )
    return db.execute("""SELECT s.start,s.stop,e.b FROM eligible e
        CROSS JOIN occurrence o INDEXED BY occurrence_group ON o.group_id=e.g
        CROSS JOIN span s ON s.id=o.span_id WHERE o.method='text' AND o.raw_hash=e.h""")


def merge(bounds):
    result = []
    for a, b in sorted(map(tuple, bounds)):
        if result and a <= result[-1][1]:
            result[-1][1] = max(result[-1][1], b)
        else:
            result.append([a, b])
    return np.array(result, dtype=np.uint64).reshape(-1, 2)


def removal_bounds():
    db = sqlite3.connect(
        (AUDIT / "evidence.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    t = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    ranges = json.loads(RANGES.read_text())["ranges"]
    starts = [r["start"] for r in ranges]
    bos = Tokenizer.from_file(str(TOKENIZER)).token_to_id("<bos>")
    examples = collections.defaultdict(int)
    # Cache delimiters per physical block. Search to the source boundary if the
    # matching item lies in a long conversation or at the very start of a shard.
    from functools import lru_cache

    block = 32768

    @lru_cache(maxsize=16384)
    def boundaries(k):
        a = k * block
        return np.flatnonzero(t[a : a + block] == bos) + a

    def extent(a, b):
        src = ranges[bisect.bisect_right(starts, a) - 1]
        assert b <= src["end"]
        k = a // block
        while True:
            v = boundaries(k)
            j = v.searchsorted(a, side="right")
            if j or k * block <= src["start"]:
                left = max(src["start"], int(v[j - 1]) if j else src["start"])
                break
            k -= 1
        k = b // block
        while True:
            v = boundaries(k)
            j = v.searchsorted(b)
            if j < len(v) or (k + 1) * block >= src["end"]:
                right = min(src["end"], int(v[j]) if j < len(v) else src["end"])
                break
            k += 1
        return left, right

    for a, b, bits in eligible_hits(db):
        examples[extent(a, b)] |= bits
    print("matched examples", len(examples), flush=True)
    base = np.load(AUDIT / "decontamination-baseline-intervals.npy")
    policies = {
        "baseline": 0,
        "passages": 1,
        "questions_20": 4,
        "combined_12": 3,
        "combined_20": 5,
        "combined_32": 9,
    }
    bounds = {
        k: merge(
            [
                *base.tolist(),
                *(interval for interval, hit in examples.items() if hit & bits),
            ]
        )
        for k, bits in policies.items()
    }
    db.close()
    return bounds, max(b - a for a, b in examples)


def main():
    bounds, largest = removal_bounds()
    policies = tuple(bounds)
    t = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    # All policies are subsets of the most inclusive policy. Use it as a
    # coarse filter before binary-searching the exact intervals for each policy.
    shift = 14
    touched = np.zeros((len(t) >> shift) + 1, dtype=bool)
    for a, b in bounds["combined_12"].tolist():
        touched[a >> shift : ((b - 1) >> shift) + 1] = True

    def epoch(i):
        d = CORPUS / f"epoch_{i}"
        arrays = [
            np.load(d / (k + ".npy"), mmap_mode="r")
            for k in ("inst_start", "inst_len", "resp_start", "resp_len")
        ]
        totals = {k: [0, 0] for k in policies}
        for base_row in range(0, len(arrays[0]), 2**20):
            a, b, x, y = [v[base_row : base_row + 2**20] for v in arrays]
            assert np.max(b + y) <= 4097
            coarse = np.zeros(len(a), dtype=bool)
            for s, l in ((a, b), (x, y)):
                coarse |= (l != 0) & (
                    touched[s >> shift] | touched[(np.maximum(s + l, 1) - 1) >> shift]
                )
            a, b, x, y = (v[coarse] for v in (a, b, x, y))
            for k, edges in bounds.items():
                mask = np.zeros(len(a), dtype=bool)
                for s, l in ((a, b), (x, y)):
                    j = edges[:, 1].searchsorted(s, side="right")
                    ok = (l > 0) & (j < len(edges))
                    mask[ok] |= edges[j[ok], 0] < (s[ok] + l[ok])
                totals[k][0] += int(mask.sum())
                totals[k][1] += int((b[mask] + y[mask]).sum())
        return totals

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        epochs = list(pool.map(epoch, range(3)))
    results = {}
    for k, edges in bounds.items():
        results[k] = {
            "stored_tokens": int((edges[:, 1] - edges[:, 0]).sum()),
            "epoch_rows": [d[k][0] for d in epochs],
            "epoch_tokens": [d[k][1] for d in epochs],
        }
    prev = json.loads((AUDIT / "decontamination-baseline.json").read_text())
    assert results["baseline"]["stored_tokens"] == prev["stored_tokens_to_remove"]
    assert results["baseline"]["epoch_rows"] == [
        d["rows_to_remove"] for d in prev["epochs"]
    ]
    assert results["baseline"]["epoch_tokens"] == [
        d["scheduled_tokens_to_remove"] for d in prev["epochs"]
    ]
    report = {
        "scope": "Verbatim full context/passage fields and EuroEval summarization or reading-comprehension text; question/prompt fields and EuroEval instruction/knowledge/commonsense/tool-calling text with 8 distinct casefolded words and the stated minimum word count. Includes demonstrations. BOS-delimited examples within source ranges.",
        "results": results,
        "largest_matched_example_tokens": largest,
    }
    (AUDIT / "verbatim-removal-impact.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
