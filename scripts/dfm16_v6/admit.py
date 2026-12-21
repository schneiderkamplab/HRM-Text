"""Audit decisions, independent rendered-answer checks and exact source anchoring."""

import gzip
import hashlib
import json
import random
import re
import subprocess
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_qualify.build import D
from scripts.dfm16_qualify.supplements import prepare, put
from scripts.dfm16_v6.compact import OUT, V5, Q, V, guard, load, policy
from scripts.dfm16_v6.generate import MODELS, SYN, rows
from scripts.dfm16_v6.review import candidates

# Only changes directly checked in full two-turn context.
APPROVED = {
    "a4f2bd0a1b": ("þessu setningu", "þessari setningu"),
    "d3e777ed48": ("60 miili tunnist", "60 miili tunnis"),
    "70a10af322": ("Ten tenisový sada", "Ta tenisová sada"),
}


def exact(expr):
    """Independent parser for displayed arithmetic, without executing strings."""
    terms = re.findall(r"\d+|[^\s]", expr)[::-1]

    def parse(priority):
        x = terms.pop()
        if x == "(":
            value = parse(0)
            if terms.pop() != ")":
                raise ValueError(expr)
        elif x == "-":
            value = -parse(3)
        else:
            value = Fraction(int(x))
        while terms and terms[-1] != ")":
            op = terms[-1]
            level = {"+": 1, "-": 1, "×": 2, "/": 2}[op]
            if level <= priority:
                break
            terms.pop()
            other = parse(level)
            if op == "+":
                value += other
            elif op == "-":
                value -= other
            elif op == "×":
                value *= other
            else:
                value /= other
        return value

    value = parse(0)
    if terms:
        raise ValueError(expr)
    return value


def valid_math(prompt, answer):
    body = prompt.split(": ")[1]
    if "=" in body:
        a, b, c = map(int, re.fullmatch(r"(\d+)x \+ (\d+) = (-?\d+)", body).groups())
        return a > 0 and answer == "x = " + str(Fraction(c - b, a))
    return str(exact(body)) == answer


def votes(prefix=""):
    return [
        {r["id"]: r["decision"] for r in rows(V / (prefix + m + ".jsonl"))}
        for m in MODELS[:2]
    ]


def proposals():
    judges = votes()
    fo = votes("fo-")
    if not all(
        sum(k.endswith("/wrong") and v == "reject" for k, v in j.items()) == 32
        for j in fo
    ):
        raise ValueError("control failure")
    for r in rows(V / "fo.jsonl"):
        _, text = r["prompt"].split("\n\n")
        selected = [s for s in re.split(r"(?<=\.) ", text) if r["word"] in s.split()]
        if selected != [r["answer"]]:
            raise ValueError(r["id"])
        yield r, None if all(j[r["id"]] == "accept" for j in fo) else "review"
    subset = list(rows(V / "math.jsonl"))
    templates = {}
    for r in subset:
        if not valid_math(r["prompt"], r["answer"]):
            raise ValueError(r)
        templates.setdefault(r["language"] + r["prompt"].split(":")[0], r["id"])
    random.Random(16061).shuffle(subset)
    count = Counter()
    for r in subset:
        probe = templates[r["language"] + r["prompt"].split(":")[0]]
        key = r["language"], re.sub(r"\d+", "N", r["expression"].replace(" ", ""))
        reason = None
        if not all(
            j[probe + "/accept"] == "accept" and j[probe + "/reject"] == "reject"
            for j in judges
        ):
            reason = "template_review"
        elif count[key] >= 32:
            reason = "pattern_cap"
        else:
            count[key] += 1
        yield r, reason
    unresolved = {r["id"]: r for r in rows(D / "unresolved.jsonl")}
    sources = {r["id"]: r for r in rows(D / "sample.jsonl")}
    edits = {k: p for k, _, p in candidates()}
    for k, item in unresolved.items():
        key = k[:10]
        if key not in APPROVED:
            yield (
                {"id": k, "kind": "edit", "language": item["language"]},
                ("unverified" if k in edits else "no_safe_line_edit"),
            )
            continue
        old, new = APPROVED[key]
        messages = sources[k]["messages"]
        if (
            not all(j[k] == "accept" for j in judges)
            or len(messages) != 2
            or messages[0]["content"].count(old) != 1
        ):
            raise ValueError(k)
        messages[0]["content"] = messages[0]["content"].replace(old, new)
        if messages != edits[k]["dialogue"]:
            raise ValueError("off-target change")
        yield (
            {
                "id": k,
                "start": item["start"],
                "end": item["end"],
                "language": item["language"],
                "kind": "edit",
                "prompt": messages[0]["content"],
                "answer": messages[1]["content"],
            },
            None,
        )


def duplicate_check(records):
    keys = {"".join(r["prompt"].casefold().split()): r["id"] for r in records}
    if len(keys) != len(records):
        raise ValueError("duplicate replacement")
    for p in SYN.glob("*.json"):
        with gzip.open(json.loads(p.read_text())["train"]) as f:
            for r in map(json.loads, f):
                if "".join(r["messages"][0]["content"].casefold().split()) in keys:
                    raise ValueError("existing prompt")


def scan():
    data = OUT / "tokens.suffix.npy"
    a = np.load(data, "r")
    groups, _ = prepare()
    spans = []
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        tmp = Path(tmp)
        with (tmp / "extra").open("wb") as f:
            for b in groups:
                put(f, b)
        for queries in [Q / "queries.bin", tmp / "extra"]:
            subprocess.run(
                [
                    Q / "scan",
                    Q / "vocab.bin",
                    queries,
                    data,
                    str(a.offset),
                    str(len(a)),
                    tmp / "hits",
                    "0",
                ],
                check=True,
            )
            for line in (tmp / "hits").read_text().splitlines():
                _, left, right = map(int, line.split())
                spans.append((left, right))
    return spans


def main():
    omitted = Counter()
    admitted = []
    overlap = load(V, "overlap")
    m, w = load(D, "policy"), load(Q, "withdraw")
    with (V / "decisions.jsonl").open("w") as f:
        for r, reason in proposals():
            if not reason:
                j = r["start"]
                if not (m[j] or w[j]) or j + 1 != r["end"]:
                    raise ValueError(r)
                if overlap[j]:
                    reason = "overlap"
            if reason:
                omitted[reason] += 1
            else:
                admitted.append(r)
            print(
                json.dumps({"id": r["id"], "kind": r["kind"], "reason": reason}), file=f
            )
    if len({r["id"] for r in admitted}) != len(admitted):
        raise ValueError("duplicate")
    print(omitted, Counter(r["kind"] for r in admitted), flush=True)
    duplicate_check(admitted)
    return write(admitted, omitted)


def write(admitted, omitted):
    tokenizer = Tokenizer.from_file(
        json.loads((V5 / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    parts = json.loads((V5 / "tokens.parts.json").read_text())
    base = parts["base_length"] - int(np.diff(policy()).sum())
    suffix = load(V5, "tokens.suffix").tolist()
    with (V / "admitted.jsonl").open("w") as f:
        for r in admitted:
            values = []
            for text in [
                "<bos><|turn>user\n" + r["prompt"] + "<turn|>\n<|turn>model\n",
                r["answer"] + "<turn|>\n",
            ]:
                ids = tokenizer.encode(text, add_special_tokens=False).ids
                if tokenizer.decode(ids, skip_special_tokens=False) != text:
                    raise ValueError("round trip")
                values.extend([base + len(suffix), len(ids)])
                suffix.extend(ids)
            if values[1] + values[3] > 4097:
                raise ValueError("length")
            print(json.dumps(dict(**r, fields=values), ensure_ascii=False), file=f)
    a = np.array(suffix, dtype=np.int32)
    np.save(OUT / "tokens.suffix.npy", a)
    parts.update(
        base_length=base,
        suffix_length=len(a),
        suffix_sha256=hashlib.sha256(a).hexdigest(),
    )
    (OUT / "tokens.parts.json").write_text(json.dumps(parts, indent=2))
    spans = scan()
    if spans:
        ids = {
            r["id"]
            for r in rows(V / "admitted.jsonl")
            if any(
                r["fields"][0] < base + b and sum(r["fields"][2:]) > base + a
                for a, b in spans
            )
        }
        if not ids:
            raise ValueError("inherited suffix")
        print("new overlap", len(spans), len(ids), flush=True)
        omitted["benchmark"] += len(ids)
        decisions = list(rows(V / "decisions.jsonl"))
        with (V / "decisions.jsonl").open("w") as f:
            for d in decisions:
                if d["id"] in ids and d["reason"] is None:
                    d["reason"] = "benchmark"
                print(json.dumps(d), file=f)
        return write([r for r in admitted if r["id"] not in ids], omitted)
    load_strict = load(V, "strict-targets")
    if any(load_strict[r["start"]] for r in admitted):
        raise ValueError("additional DaLA exclusion")
    (V / "admission.json").write_text(
        json.dumps(
            {
                "cases": Counter(r["kind"] for r in admitted),
                "languages": Counter(r["language"] for r in admitted),
                "held": omitted,
                "scan_hits": 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    guard()
    main()
