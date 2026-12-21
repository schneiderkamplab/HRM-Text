"""Check generated edits against pinned forms and the actual token spans of every turn."""

import json
import re

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.index import BASE, ROOT
from scripts.dfm16_pairs.policy import read
from scripts.dfm16_v5.audit import D, packet, run
from scripts.dfm16_v5.repair import canonical, parts


def load(name):
    with (D / (name + ".jsonl")).open() as f:
        yield from map(json.loads, f)


def independent(text):
    # Explicit, case-sensitive replacement table maintained separately from model output.
    for a, b in [
        ("til rådighet", "til rådvelde"),
        ("Hvis du", "Dersom du"),
        ("hvis du", "dersom du"),
        ("ein stor bestilling", "ei stor bestilling"),
        ("ein bestilling", "ei bestilling"),
    ]:
        text = re.sub(r"\b" + a + r"\b", b, text)
    return text


def checked(r, p):
    expected = {(i, j): s for _, i, j, s in parts(r)}
    if not expected or len(expected) != len(p["edits"]):
        return False
    for e in p["edits"]:
        s = expected.pop((e["turn"], e["line"]), None)
        if (
            s != e["before"]
            or independent(s) == s
            or e["generation"]["decision"] != independent(s).strip()
            or canonical(s) != independent(s)
        ):
            return False
        if "`" in s and any(independent(seg) != seg for seg in s.split("`")[1::2]):
            return False
    return not expected


def repaired():
    proposals = {r["id"]: r for r in load("proposals")}
    for r in load("sample"):
        if r["id"] not in proposals or not checked(r, proposals[r["id"]]):
            continue
        for m in r["messages"]:
            if m.get("content"):
                m["content"] = independent(m["content"])
        yield r


def review():
    for r in repaired():
        yield r["id"], "nn", packet("nn", r["messages"])


def transform(tok, v, a, original):
    patches = []
    for i, rec in enumerate(a):
        for kind, b, l in [("inst", "a", "b"), ("resp", "x", "y")]:
            start, n = int(rec[b]), int(rec[l])
            ids = v[start : start + n].tolist()
            text = tok.decode(ids, skip_special_tokens=False)
            revised = independent(text)
            if revised == text:
                continue
            if (
                canonical(text) != revised
                or tok.encode(text, add_special_tokens=False).ids != ids
            ):
                raise ValueError("non-reversible")
            vals = tok.encode(revised, add_special_tokens=False).ids
            if tok.decode(vals, skip_special_tokens=False) != revised:
                raise ValueError("unstable tokenization")
            if re.findall(r"<[^>]+>|\d+", text) != re.findall(r"<[^>]+>|\d+", revised):
                raise ValueError("changed controls or digits")
            patches.append({"offset": i, "kind": kind, "tokens": vals, "old_length": n})
    if not patches:
        raise ValueError("unmapped edit")
    # Every occurrence must be covered, including repeated history in later prompts.
    turns = original["messages"]
    if any(
        m["role"] != ("user" if j % 2 == 0 else "assistant")
        for j, m in enumerate(turns)
    ) or len(turns) != 2 * len(a):
        raise ValueError("turn shape")
    expected = set()
    for j, m in enumerate(turns):
        if independent(m["content"]) != m["content"]:
            if j % 2:
                expected.add((j // 2, "resp"))
            for later in range((j + 1) // 2, len(a)):
                expected.add((later, "inst"))
    if expected != {(p["offset"], p["kind"]) for p in patches}:
        raise ValueError("incomplete history")
    return patches


def main():
    run("second_read", review)
    decisions = {r["id"]: r["decision"] for r in load("second_read")}
    candidates = {
        r["id"]: r for r in load("sample") if decisions.get(r["id"]) == "accept"
    }
    a = np.load(ROOT / "targets.npy", "r")
    v = np.load(BASE / "tokens.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    with (D / "patches.jsonl").open("w") as f:
        for r in read("conversation-map"):
            if r["id"] not in candidates:
                continue
            record = {"id": r["id"], "start": r["start"], "end": r["end"]}
            try:
                record["patches"] = transform(
                    tok, v, a[r["start"] : r["end"]], candidates[r["id"]]
                )
            except ValueError as exc:
                record["error"] = str(exc)
            print(json.dumps(record), file=f)


if __name__ == "__main__":
    main()
