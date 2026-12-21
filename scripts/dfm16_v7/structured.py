"""Re-encode structured source targets with their original length settings."""

import gzip
import hashlib
import json
import os
from multiprocessing import get_context
from pathlib import Path

import jinja2
import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_v7.census import BASE, V, load
from scripts.dfm16_v7.protocol import normalize
from scripts.dfm16_v7.source import S, original
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example

DTP = [
    ("row", "i4"),
    ("turn", "i4"),
    ("a", "i4"),
    ("b", "i4"),
    ("hash", "V16"),
    ("reason", "S48"),
]


def segment(job):
    i, path, start, end, limit, preserve = job
    out = []
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as f:
        f.seek(start)
        for n, line in enumerate(f):
            r = json.loads(line, strict=False)
            try:
                norm, tools = normalize(r, strict_order=False)
                reason = ""
            except (
                ValueError,
                TypeError,
                SyntaxError,
                KeyError,
                AttributeError,
                OverflowError,
            ) as e:
                reason = (str(e) if type(e) is ValueError else type(e).__name__)[:45]
            for ex in examples_from_messages(
                r["messages"], r.get("tools"), r.get("target_message_index")
            ):
                pair = tokenize_example(tok, template, ex, False, limit, preserve)
                if not pair:
                    continue
                a, b = pair
                j = len(ex.prompt_messages)
                problem = reason
                if not problem and (
                    norm[j] != ex.assistant_message
                    or norm[:j] != ex.prompt_messages
                    or tools != ex.tools
                ):
                    problem = "noncanonical"
                if (
                    51 in b
                    or 46 in b
                    or 47 in b
                    or 50 in b[:-1]
                    or b.count(48) != b.count(49)
                    or (48 in b and b[-2:] != [49, 50])
                ):
                    problem = "boundary"
                out.append(
                    (
                        n,
                        j,
                        len(a),
                        len(b),
                        hashlib.blake2b(
                            np.array(a + b, dtype="<i4"), digest_size=16
                        ).digest(),
                        problem.encode(),
                    )
                )
            if end and f.tell() >= end:
                break
    return i, n + 1, np.array(out, dtype=DTP)


def jobs(i):
    path = original(i)
    meta = json.loads((Path(S[i]["path"]) / "metadata.json").read_text())
    cuts = [0]
    if path.suffix != ".gz":
        with path.open("rb") as f:
            for j in range(4000000, path.stat().st_size, 4000000):
                f.seek(j)
                f.readline()
                if f.tell() < path.stat().st_size:
                    cuts.append(f.tell())
    for a, b in zip(cuts, cuts[1:] + [0], strict=True):
        yield (
            i,
            path,
            a,
            b,
            meta.get("max_seq_len"),
            meta.get("preserve_first_user", False),
        )


def run(ids):
    global tok, template
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    template = jinja2.Environment().from_string(
        (BASE / "chat_template.jinja").read_text()
    )
    tasks = [j for i in ids for j in jobs(i)]
    print(len(tasks), flush=True)
    offsets = {i: 0 for i in ids}
    groups = {i: [] for i in ids}
    with get_context("fork").Pool(48) as pool:
        for idx, (i, n, a) in enumerate(pool.imap(segment, tasks)):
            a["row"] += offsets[i]
            offsets[i] += n
            groups[i].append(a)
            if idx % 25 == 0:
                print(idx, i, flush=True)
            if idx + 1 == len(tasks) or tasks[idx + 1][0] != i:
                result = np.concatenate(groups.pop(i))
                src = Path(S[i]["path"])
                if not all(
                    np.array_equal(result[k], load(src, key))
                    for k, key in [("a", "inst_len"), ("b", "resp_len")]
                ):
                    print(
                        "mismatch",
                        i,
                        len(result),
                        len(load(src, "inst_len")),
                        flush=True,
                    )
                np.save(V / f"turns-{i}.npy", result)


if __name__ == "__main__":
    ids = {i for i, u, k in map(json.loads, (V / "flags.jsonl").open())}
    run(
        sorted(
            i
            for i in ids
            if S[i]["source"].startswith(("dfm11-", "dolci_tool_use_repaired", "dfm8-"))
        )
    )
