"""Reconcile per-turn reviews and exclude affected histories before repacking."""

from collections import Counter

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.screened_patch import compact, publish
from scripts.dfm16_v12.tool_deliverables import BASE, DEST, MODELS, ROOT, prepare
from scripts.dfm16_v12.trial_inputs import verify_math, verify_subset

PIN = "c714ab0205e3ec4ea99730526452c374715e62bfe1495cd3d0a2bd27882aa145"
NOTES = {
    22: ("clear", "Requested headlines are complete. Links not requested."),
    41: ("hold", "Promises a download from truncated QR data."),
    49: ("inspect", "Claims local download from tile URL."),
    63: ("hold", "No tile supplied for the requested preview."),
    69: ("hold", "Placeholder boundary is described as retrieved."),
    97: ("inspect", "Retrieval confirmed but tile locations questionable."),
    109: ("hold", "Unsupported claims about author popularity and video contents."),
    121: ("clear", "Titles and views supplied. Missing thumbnail URLs not requested."),
    122: (
        "hold",
        "Drops second movie and presents a non-prefix title as the prefix match.",
    ),
}


def disposition(refs, verdicts):
    if not refs:
        raise ValueError("unlinked finding")
    states = set()
    for k, t, g in refs:
        if (
            not g
            or t not in ("target", "history", "pending_call")
            or (k is None) != (t == "pending_call")
        ):
            raise ValueError("invalid turn")
        states.add("pending_call" if k is None else verdicts[k])
    for label in (
        "reject",
        "disagree",
        "unresolved",
        "hold",
        "inspect",
        "pending_call",
        "clear",
    ):
        if label in states:
            return label
    raise ValueError("unknown status")


def main():
    report = DEST / "receipt.json"
    proof = load(report)
    if (
        proof["models"] != list(MODELS)
        or proof["parent"] != file_hash(BASE / "incomplete-01.json")
        or proof["pins"]["cases.jsonl"] != PIN
    ):
        raise ValueError("review drift")
    for f, h in proof["pins"].items():
        if file_hash(DEST / f) != h:
            raise ValueError("changed review")
    items, links = prepare()
    verdicts = {}
    accepted = set()
    for i, ((k, _, _), r) in enumerate(
        zip(items, rows(DEST / "votes.jsonl"), strict=True)
    ):
        if r["key"] != k or len(r["votes"]) != 2:
            raise ValueError("vote order")
        if r["votes"] == ["accept", "accept"]:
            accepted.add(i)
            verdicts[k] = NOTES[i][0]
        elif r["votes"] == ["reject", "reject"]:
            verdicts[k] = "reject"
        else:
            verdicts[k] = (
                "disagree" if set(r["votes"]) == {"accept", "reject"} else "unresolved"
            )
    if accepted != set(NOTES):
        raise ValueError("editorial coverage")
    decisions = [
        {"id": r["id"], "status": disposition(r["refs"], verdicts)} for r in links
    ]
    path = DEST / "decisions.jsonl"
    immutable_rows(path, decisions)
    counts = Counter(r["status"] for r in decisions)
    excluded = {r["id"] for r in decisions if r["status"] != "clear"}
    proof_path = DEST / "selection.json"
    immutable(
        proof_path,
        {
            "training_ready": False,
            "receipt": file_hash(report),
            "decisions": file_hash(path),
            "counts": counts,
            "notes": {str(i): list(v) for i, v in NOTES.items()},
        },
    )
    print(counts, flush=True)
    verify_math(BASE, "combined")
    name = "patch-493980"
    src = BASE / name
    data = np.load(src / "rows.npy", "r")
    tokens = np.load(src / "tokens.suffix.npy", "r")
    ids = data[:, 0].tolist()
    if not {r["id"] for r in decisions} <= set(ids) or len(set(ids)) != len(ids):
        raise ValueError("patch identity")
    keep = [i for i, k in enumerate(ids) if k not in excluded]
    proposal = [{"patch_index": i, "id": ids[i]} for i in keep]
    exposure = [
        {
            "id": k,
            "exposure": "excluded" if k in excluded else "unflagged",
            "flagged_prefixes": [],
        }
        for k in ids
    ]
    selected, packed = compact(data, tokens, proposal, exposure)
    verify_subset(data, tokens, selected, packed, keep)
    publish(
        ROOT,
        ROOT / "delivery-screened-01",
        name,
        selected,
        packed,
        {
            "selection": file_hash(proof_path),
            "parent": file_hash(BASE / "receipt.json"),
        },
    )


if __name__ == "__main__":
    main()
