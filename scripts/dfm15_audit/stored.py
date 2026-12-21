"""Verify adjacent stored turns independently of sampled epoch memberships."""

import bisect
import json
from functools import lru_cache

import numpy as np
from tokenizers import Tokenizer

from .manifest import RANGES
from .review import assess


def stored_turn_reader(corpus, tokenizer_path):
    tokens = np.load(corpus / "tokens.npy", mmap_mode="r")
    maximum = json.loads((corpus / "metadata.json").read_text())["max_seq_len"]
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    ranges = json.loads(RANGES.read_text())["ranges"]
    starts = [r["start"] for r in ranges]
    bos, turn, end = [tokenizer.token_to_id(v) for v in ("<bos>", "<|turn>", "<turn|>")]

    @lru_cache(maxsize=2048)
    def read(start, stop):
        source = bisect.bisect_right(starts, start) - 1
        if source < 0 or stop > ranges[source]["end"]:
            return None
        a = max(starts[source], stop - maximum)
        prior = np.flatnonzero(tokens[a : start + 1] == bos)
        if not len(prior):
            return None
        beginning = a + int(prior[-1])
        limit = min(beginning + maximum, ranges[source]["end"])
        body = tokens[beginning:limit]
        following = np.flatnonzero(body[1:] == bos)
        boundary_known = bool(len(following)) or limit == ranges[source]["end"]
        if len(following):
            body = body[: int(following[0]) + 1]
        headers = np.flatnonzero(body == turn)
        for i in range(len(headers) - 1):
            pos = int(headers[i])
            next_pos = int(headers[i + 1])
            closes = np.flatnonzero(body[pos + 1 : next_pos] == end)
            if len(closes) != 1:
                continue
            close = pos + 1 + int(closes[0])
            if not beginning + pos < start < stop <= beginning + close:
                continue
            user = tokenizer.decode(
                body[pos + 1 : close].tolist(), skip_special_tokens=False
            )
            if not user.startswith("user\n"):
                continue
            after = int(headers[i + 2]) if i + 2 < len(headers) else len(body)
            ends = np.flatnonzero(body[next_pos + 1 : after] == end)
            if len(ends) != 1:
                continue
            reply_end = next_pos + 1 + int(ends[0])
            model = tokenizer.decode(
                body[next_pos + 1 : reply_end].tolist(), skip_special_tokens=False
            )
            if not model.startswith(("model\n", "assistant\n")):
                continue
            role = (
                "assistant_history"
                if i + 2 < len(headers)
                else "final_assistant" if boundary_known else "assistant"
            )
            return (
                user[5:],
                model.split("\n", 1)[1],
                beginning,
                beginning + next_pos,
                beginning + reply_end + 1,
                role,
            )
        return None

    return read


def verify_stored_range(
    db, out, read, base, stop, span_start, span_stop, *, separate_proofs=False
):
    query = """
      SELECT DISTINCT s.id,s.start,s.stop FROM field f JOIN occurrence o ON o.group_id=f.group_id
      JOIN span s ON s.id=o.span_id LEFT JOIN witness w ON w.item_id=f.item_id AND w.span_id=s.id
      WHERE f.item_id=? AND o.span_id>=? AND o.span_id<? AND f.verify=1 AND o.method='text' AND w.item_id IS NULL
    """
    if separate_proofs:
        query = query.replace("LEFT JOIN witness ", "LEFT JOIN proofs.witness ")
    for item_id, blob in db.execute(
        "SELECT id,data FROM item WHERE id>=? AND id<?", (base, stop)
    ):
        item = json.loads(blob)
        if not item["answers"]:
            continue
        required = set(item["fields"]) - {"paired_variant", "correction"}
        for span, start, stop in db.execute(query, (item_id, span_start, span_stop)):
            turns = read(start, stop)
            if turns is None:
                continue
            user, reply, beginning, response_start, response_stop, role = turns
            visible, choices, answer = assess(item, user, reply)
            if (
                answer
                and required.issubset(visible)
                and (item["task"] != "MMLU" or choices)
            ):
                out.execute(
                    "INSERT INTO stored_witness VALUES (?,?,?,?,?,?,?)",
                    (
                        item_id,
                        span,
                        beginning,
                        response_start,
                        response_stop,
                        role,
                        reply,
                    ),
                )


def verify_stored(db, corpus, tokenizer_path):
    if db.execute("SELECT 1 FROM completed WHERE step='stored answers'").fetchone():
        return
    read = stored_turn_reader(corpus, tokenizer_path)
    for base in range(0, db.execute("SELECT count(*) FROM item").fetchone()[0], 1000):
        step = f"stored/{base}"
        if db.execute("SELECT 1 FROM completed WHERE step=?", (step,)).fetchone():
            continue
        with db:
            verify_stored_range(db, db, read, base, base + 1000, 0, 2**63 - 1)
            db.execute("INSERT INTO completed VALUES (?)", (step,))
    with db:
        db.execute("INSERT INTO completed VALUES ('stored answers')")
