"""Reconcile saved delivery patch with raw review journals and parent token spans."""

from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v12.tool_deliverables import BASE, DEST, MODELS, ROOT
from scripts.dfm16_v12.tool_delivery_patch import NOTES, PIN
from scripts.dfm16_v12.trial_inputs import verify_math, verify_subset


def main():
    verify_math(BASE, "combined")
    out = ROOT / "delivery-screened-01"
    src = BASE / "patch-493980"
    dst = out / src.name
    receipt = load(out / "receipt.json")
    loader = load(dst / "loader.json")
    selection = load(DEST / "selection.json")
    review = load(DEST / "receipt.json")
    pins = {
        BASE / "receipt.json": receipt["parent"],
        DEST / "selection.json": receipt["selection"],
        dst / "loader.json": receipt["loader"],
        dst / "tokens.suffix.npy": loader["tokens_sha256"],
        dst / "rows.npy": loader["indices_sha256"],
        DEST / "receipt.json": selection["receipt"],
        DEST / "decisions.jsonl": selection["decisions"],
        BASE / "incomplete-01.json": review["parent"],
        BASE / "incomplete-01.jsonl": load(BASE / "incomplete-01.json")["flags"],
    }
    pins.update({DEST / f: h for f, h in review["pins"].items()})
    if (
        any(file_hash(p) != h for p, h in pins.items())
        or pins[DEST / "cases.jsonl"] != PIN
        or receipt["training_ready"]
        or receipt["overlap"]
    ):
        raise ValueError("receipt drift")
    cases = list(rows(DEST / "cases.jsonl"))
    keys = [digest(r["messages"]) for r in cases]
    if keys != [r["key"] for r in cases] or len(set(keys)) != len(keys):
        raise ValueError("case key drift")
    valid = set(keys)
    for model in MODELS:
        (journal,) = [p for p in pins if p.name.startswith(model + "-")]
        votes = read_votes(rows(journal), model, set(keys))
        valid.intersection_update(
            k for k, r in votes.items() if r["decision"] == "accept"
        )
    if valid != {keys[i] for i in NOTES}:
        raise ValueError("unreviewed case")
    clear = {keys[i] for i, (decision, _) in NOTES.items() if decision == "clear"}
    rejected = set()
    counts = Counter()
    for flag, link, d in zip(
        rows(BASE / "incomplete-01.jsonl"),
        rows(DEST / "links.jsonl"),
        rows(DEST / "decisions.jsonl"),
        strict=True,
    ):
        if not (flag["id"] == link["id"] == d["id"]) or sorted(
            flag["issues"]
        ) != sorted(x for _, _, g in link["refs"] for x in g):
            raise ValueError("flag linkage")
        if all(k in clear and t != "pending_call" for k, t, _ in link["refs"]) != (
            d["status"] == "clear"
        ):
            raise ValueError("unsafe retention")
        counts[d["status"]] += 1
        if d["status"] != "clear":
            rejected.add(d["id"])
    if counts != selection["counts"]:
        raise ValueError("decision totals")
    old, tokens, new, packed = [
        np.load(p / f, "r")
        for p in (src, dst)
        for f in ("rows.npy", "tokens.suffix.npy")
    ]
    keep = np.flatnonzero(~np.isin(old[:, 0], list(rejected)))
    if (
        len(keep) + len(rejected) != len(old)
        or len(new) != receipt["rows"]
        or len(new) != loader["checked"]
        or len(packed) != receipt["tokens"]
        or int(new[:, 7].sum()) != receipt["labels"]
    ):
        raise ValueError("coverage")
    verify_subset(old, tokens, new, packed, keep)
    immutable(
        out / "checked.json",
        {
            "training_ready": False,
            "receipt": file_hash(out / "receipt.json"),
            "excluded": len(rejected),
            "rows": len(new),
            "cases": len(cases),
        },
    )
    print(len(rejected), len(new), len(packed))


if __name__ == "__main__":
    main()
