"""Compare frozen inspection notes with pre-inspection selections and direct votes."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12 import tool_inspection
from scripts.dfm16_v12.pool import Q

PINS = {
    "inspection-750.json": "6b4618a31b5ee1b77b6a66b984af729c9373f9e45e4f430b387a44c8889144af",
    "manual-readback.json": "55b6c3b1ae331f5ad2439cd797cd4e29583b878349cd5f75847c824b2e307223",
    "../reviews.jsonl": "f09deae84bb259acd3eb5d74d6af48e746660c38ec0aa5b3632aeab4a161343c",
}


def compare(packets, notes, keys, screened, votes, draw, surviving):
    groups = defaultdict(Counter)
    selection = defaultdict(Counter)
    direct = defaultdict(Counter)
    reasons = defaultdict(Counter)
    seen = set()
    for packet, note, key, readback in zip(packets, notes, keys, screened, strict=True):
        k = packet["id"]
        if (
            k in seen
            or any(x["id"] != k for x in (note, key, readback))
            or key["group"] != readback["group"]
            or key["retained"] is not (readback["screened"] == "retained")
            or (k in surviving and not key["retained"])
        ):
            raise ValueError("sample identity")
        seen.add(k)
        label = "accepted" if key["retained"] else "held"
        d = note["decision"]
        groups[key["group"] + "-" + label][d] += 1
        selection[label][d] += 1
        reasons[readback["screened"]][d] += 1
        if k in surviving:
            selection["after_automatic_screens"][d] += 1
        by_model = votes.get(tuple(packet["source"][:3]), {})
        for model, verdict in by_model.items():
            direct[model + "/" + verdict][d] += 1
        if len(by_model) == 2:
            direct["pair/" + "/".join(by_model[m] for m in sorted(by_model))][d] += 1
        elif not by_model:
            direct["no_direct_votes"][d] += 1
        else:
            raise ValueError("partial vote pair")
    if {k: v.total() for k, v in groups.items()} != {
        k: v["drawn"] for k, v in draw.items()
    }:
        raise ValueError("stratum size")
    return {
        "strata": groups,
        "sample": selection,
        "direct": direct,
        "dispositions": reasons,
    }


def main():
    root = Q / "combined"
    for path, pin in PINS.items():
        if file_hash(root / path) != pin:
            raise ValueError(path)
    audit = load(root / "manual-readback.json")
    for path in ("manual-draw.json", "manual-screened-key.jsonl"):
        if file_hash(root / path) != audit["hashes"][path]:
            raise ValueError(path)
    draw = load(root / "manual-draw.json")
    for kind in ("input", "key"):
        if file_hash(root / f"manual-{kind}.jsonl") != draw[kind + "_sha256"]:
            raise ValueError(kind)
    packets = list(rows(root / "manual-input.jsonl"))
    notes = tool_inspection.reconcile(
        packets,
        Path(tool_inspection.__file__).with_suffix(".tsv").read_text().splitlines(),
    )
    if notes != load(root / "inspection-750.json")["decisions"]:
        raise ValueError("changed inspection")
    coords = {tuple(p["source"][:3]) for p in packets}
    votes = defaultdict(dict)
    for coord, model, kind, _, verdict in rows(root / "../reviews.jsonl"):
        point = tuple(coord)
        if point in coords:
            if kind != "quality" or model in votes[point]:
                raise ValueError("vote identity")
            votes[point][model] = verdict
    folder = root / "editorial-750-stubs12"
    exclusions = folder / "exclusions.jsonl"
    retained = folder / "patch-493980/rows.npy"
    surviving = set(np.load(retained, "r")[:, 0].tolist())
    surviving.update(
        r["id"] for r in rows(exclusions) if r["reasons"] == ["inspection"]
    )
    report = compare(
        packets,
        notes,
        rows(root / "manual-key.jsonl"),
        rows(root / "manual-screened-key.jsonl"),
        votes,
        draw["counts"],
        surviving,
    )
    immutable(
        root / "inspection-calibration-01.json",
        dict(
            training_ready=False,
            pins=PINS,
            exclusions=file_hash(exclusions),
            retained=file_hash(retained),
            **report,
        ),
    )
    print(dict(report["sample"]), dict(report["direct"]))


if __name__ == "__main__":
    main()
