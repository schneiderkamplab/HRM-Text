"""Repair only unmatched closing brackets in a terminal boxed format instruction."""

import json
import re

import numpy as np
from tokenizers import Tokenizer

from scripts.dfm16_pairs.index import BASE
from scripts.dfm16_v5.patches import ROOT, D, load, read

# Context readings of specific unresolved examples, keyed to frozen source indices.
OBSERVED = {
    (
        "is",
        "openhermes",
        3590,
    ): "Subject agreement requires báðir instead of accusative báða.",
    ("cs", "openhermes", 6426): "Bylo den lacks masculine agreement with den.",
    (
        "et",
        "math-code",
        3797,
    ): "Annan switches the request to first person. It also contains aritmiline.",
    ("ro", "math-code", 2648): "Malformed numär and unmatched end-of-box command.",
    ("fi", "math-code", 2813): "The list shifts from astetta to aste after 31.",
    (
        "uk",
        "tool-dialogue",
        1873,
    ): "Чи можу ви combines a first-person verb with a second-person pronoun.",
}


def trim(text):
    if "[" in text or text.count("]") != 1:
        return text
    return re.sub(r"(\\boxed\{[^{}\n]{1,36}\})\](?=\s*(?:<turn\|>|$))", r"\1", text)


def main():
    v = np.load(BASE / "tokens.npy", "r")
    a = np.load(ROOT / "targets.npy", "r")
    old = np.load(ROOT / "policy.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    repairs = {r["id"]: r for r in load("patches") if r.get("patches")}
    with (D / "format.jsonl").open("w") as f:
        for r in read("conversation-map"):
            if (
                r["task"] != "math-code"
                or old[r["start"]]
                or r["end"] != r["start"] + 1
            ):
                continue
            rec = a[r["start"]]
            i, n = int(rec["a"]), int(rec["b"])
            ids = v[i : i + n].tolist()
            text = tok.decode(ids, skip_special_tokens=False)
            if trim(text) == text:
                continue
            new = {"id": r["id"], "start": r["start"], "end": r["end"]}
            if r["id"] in repairs:
                # A line edit may already have changed the same instruction.
                edits = [dict(p) for p in repairs[r["id"]]["patches"]]
                for edit in edits:
                    if edit["kind"] == "inst":
                        ids = edit["tokens"]
                edits = [e for e in edits if e["kind"] != "inst"]
            else:
                edits = []
            before = tok.decode(ids, skip_special_tokens=False)
            after = trim(before)
            vals = tok.encode(after, add_special_tokens=False).ids
            if (
                before.replace("]", "") != after
                or tok.decode(vals, skip_special_tokens=False) != after
                or tok.encode(before, add_special_tokens=False).ids != ids
            ):
                new["error"] = "unverified format"
            else:
                new["patches"] = edits + [
                    {"offset": 0, "kind": "inst", "tokens": vals, "old_length": n}
                ]
            print(json.dumps(new), file=f)


def combined():
    changes = {r["id"]: r for r in load("patches")}
    changes.update({r["id"]: r for r in load("format")})
    return changes.values()


if __name__ == "__main__":
    main()
