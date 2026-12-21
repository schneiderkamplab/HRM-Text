"""Reproduce the legacy Dolci tokenization and retain exact original turn ordinals."""

import hashlib
import json
import os
from multiprocessing import get_context
from pathlib import Path

import jinja2
import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, V, load
from scripts.dfm16_v7.source import S, original
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example

os.environ["TOKENIZERS_PARALLELISM"] = "false"


def process(job):
    i, start, stop, offset = job
    p = pq.ParquetFile(paths[i])
    turns = []
    for group in range(start, stop):
        for r in p.read_row_group(group, columns=["messages"]).to_pylist():
            for ex in examples_from_messages(r["messages"]):
                pair = tokenize_example(tok, template, ex, False)
                if pair:
                    a, b = pair
                    turns.append(
                        (
                            offset,
                            len(ex.prompt_messages),
                            len(a),
                            len(b),
                            hashlib.blake2b(
                                np.array(a + b, dtype="<i4"), digest_size=16
                            ).digest(),
                        )
                    )
            offset += 1
    return i, np.array(
        turns,
        dtype=[
            ("row", "i4"),
            ("turn", "i4"),
            ("a", "i4"),
            ("b", "i4"),
            ("hash", "V16"),
        ],
    )


def main():
    global tok, template, paths
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    paths = {i: original(i) for i in [5532, 5533]}
    jobs = []
    for i, path in paths.items():
        p = pq.ParquetFile(path)
        offset = 0
        for g in range(p.num_row_groups):
            jobs.append((i, g, g + 1, offset))
            offset += p.metadata.row_group(g).num_rows
    groups = {i: [] for i in paths}
    with get_context("fork").Pool(40) as pool:
        for j, (i, result) in enumerate(pool.imap(process, jobs)):
            groups[i].append(result)
            if j % 10 == 0:
                print(j, flush=True)
    for i, lst in groups.items():
        records = np.concatenate(lst)
        np.save(V / f"dolci-{i}.npy", records)
        path = Path(S[i]["path"])
        print(
            i,
            len(records),
            len(load(path, "inst_len")),
            np.array_equal(records["a"], load(path, "inst_len")),
            np.array_equal(records["b"], load(path, "resp_len")),
            flush=True,
        )


if __name__ == "__main__":
    main()
