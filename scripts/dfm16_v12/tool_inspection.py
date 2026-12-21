"""Pin blinded editorial notes by source and target without reading the sample key."""

from collections import Counter
from hashlib import sha256
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.pool import Q

PIN = "1892cd3433ae37458845fc8ef615c45370c29486efd44a30ebcf51628da04e16"


def reconcile(packets, lines):
    notes = []
    for i, line in enumerate(lines):
        idx, d, reason = line.split("\t")
        if int(idx) != i or d not in ("clear", "hold", "inspect") or not reason.strip():
            raise ValueError("notes")
        p = packets[i]
        if p["id"] != p["source"][3]:
            raise ValueError("target identity")
        notes.append(
            {"id": p["id"], "sha256": digest(p), "decision": d, "reason": reason}
        )
    return notes


def verify_prefixes(root, raw, notes):
    lines = raw.splitlines(keepends=True)
    for path in root.glob("inspection-[0-9][0-9][0-9].json"):
        n = int(path.stem.split("-")[1])
        prior = load(path)
        if (
            n > len(notes)
            or prior["checked"] != n
            or prior["input"] != PIN
            or prior["notes"] != sha256(b"".join(lines[:n])).hexdigest()
            or prior["decisions"] != notes[:n]
        ):
            raise ValueError(f"inspection prefix drift in {path.name}")


def main():
    root = Q / "combined"
    path = root / "manual-input.jsonl"
    if file_hash(path) != PIN or load(root / "manual-draw.json")["input_sha256"] != PIN:
        raise ValueError("draw changed")
    packets = list(rows(path))
    if len(packets) != 750 or len({p["id"] for p in packets}) != 750:
        raise ValueError("coverage")
    source = Path(__file__).with_name("tool_inspection.tsv")
    raw = source.read_bytes()
    notes = reconcile(packets, raw.decode().splitlines())
    verify_prefixes(root, raw, notes)
    counts = Counter(r["decision"] for r in notes)
    result = {
        "training_ready": False,
        "input": PIN,
        "notes": sha256(raw).hexdigest(),
        "checked": len(notes),
        "remaining": len(packets) - len(notes),
        "counts": counts,
        "records": len({tuple(p["source"][:2]) for p in packets}),
        "decisions": notes,
    }
    immutable(root / f"inspection-{len(notes):03}.json", result)
    print(len(notes), result["remaining"], counts)


if __name__ == "__main__":
    main()
