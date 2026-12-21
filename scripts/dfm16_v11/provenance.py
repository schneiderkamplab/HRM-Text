"""Resolve v7's unknown original Sapient shards by following the tokenized symlinks."""

import hashlib
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import jinja2
import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, LOG
from scripts.dfm16_v11.screen import P, Q, S, load, writable
from scripts.tokenize_chat_template import hrm_row_to_messages, tokenize_example


def trace(job):
    i, targets = job
    root = Path(S[i]["path"]).resolve()
    src = Path("data/downloads/datasets") / root.name.replace("__", "/")
    if (
        src.stat().st_size
        != json.loads((root / "metadata.json").read_text())["source_size"]
    ):
        raise ValueError("size")
    f = pq.ParquetFile(src)
    if f.metadata.num_rows != len(load(root, "inst_len")):
        raise ValueError("ordinals")
    with src.open("rb") as stream:
        pin = hashlib.file_digest(stream, "sha256").hexdigest()
    result = []
    tokens = load(root, "tokens")
    sa, sn, sx, sy = [
        load(root, key) for key in ("inst_start", "inst_len", "resp_start", "resp_len")
    ]
    off = 0
    for g in range(f.num_row_groups):
        end = off + f.metadata.row_group(g).num_rows
        selection = [(k, u) for k, u in targets if off <= u < end]
        if selection:
            table = f.read_row_group(g)
            for k, u in selection:
                row = table.slice(u - off, 1).to_pylist()[0]
                ex = hrm_row_to_messages(
                    row["condition"], row["instruction"], row["response"]
                )
                pair = tokenize_example(tok, template, ex, False)
                a, n, x, y = keys[k]
                if (
                    not pair
                    or not np.array_equal(pair[0], tokens[sa[u] : sa[u] + sn[u]])
                    or not np.array_equal(pair[1], tokens[sx[u] : sx[u] + sy[u]])
                ):
                    raise ValueError(("raw_mismatch", i, u))
                if (
                    not np.array_equal(pair[0], base[a : a + n])
                    or not np.array_equal(pair[1][:y], base[x : x + y])
                    or (len(pair[1]) != y and n + y != 4097)
                ):
                    raise ValueError(("prefix_mismatch", i, u))
                result.append(
                    {
                        "k": k,
                        "i": i,
                        "u": u,
                        "source": str(src),
                        "sha256": pin,
                        "row": u,
                        "source_exact": True,
                        "sample_complete": bool(len(pair[1]) == y),
                        "original_response_tokens": len(pair[1]),
                        "prompt_tokens": int(n),
                        "response_tokens": int(y),
                        "special_ids": sorted({int(v) for v in pair[1] if v < 106}),
                    }
                )
        off = end
    return result


if __name__ == "__main__":
    writable()
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    groups = defaultdict(list)
    for k, i, u, row, j, r in load(P, "holds").tolist():
        if r == b"unresolved_source":
            groups[i].append((k, u))
    with ProcessPoolExecutor(8) as pool:
        result = [r for part in pool.map(trace, groups.items()) for r in part]
    if len(result) != 23:
        raise ValueError("coverage")
    (Q / "provenance.json").write_text(json.dumps(result, indent=2))
