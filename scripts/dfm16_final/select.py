"""Require a single live translation with the same exact text in all epochs."""

from collections import Counter, defaultdict
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_final.edition import ROOT, combine, export
from scripts.dfm16_final.overlap import PAR, text
from scripts.dfm16_story_calibration import immutable, immutable_rows

FOLDER = ROOT / "selected"
SOURCE = "dfm16-fo-en-synthetic-r1"


def disposition(matches):
    if not matches:
        return "no live source"
    if any(r["source"] != SOURCE for _, r in matches):
        return "other source overlap"
    if (
        [e for e, r in matches] != [0, 1, 2]
        or len({tuple(r["coord"]) for _, r in matches}) != 1
        or any(len(r["matches"]) != 1 for _, r in matches)
    ):
        return "ambiguous"
    return "swap"


def selection():
    for k, v in load(ROOT / "overlap.json")["files"].items():
        if file_hash(Path(k)) != v:
            raise ValueError(k)
    full = combine()
    matches = defaultdict(list)
    for e in range(3):
        for r in rows(ROOT / f"overlap-{e}.jsonl"):
            for k in r["matches"]:
                matches[k].append((e, r))
    ids = {p["source_id"] for p in full[1482:]}
    raw = {
        r["id"]: r["messages"]
        for r in rows(PAR / "fo_en_synthetic/accepted.jsonl")
        if r["id"] in ids
    }
    decode = text()
    data = full[:1482]
    choices = []
    for p in full[1482:]:
        group = matches[p["id"]]
        action = disposition(group)
        record = {"id": p["id"], "action": action}
        if action == "swap":
            r = group[0][1]
            a, b, x, y = r["coord"]
            q, s = [m["content"] for m in raw[p["source_id"]]]
            if (
                decode(a, b) != "<bos><|turn>user\n" + q + "<turn|>\n<|turn>model\n"
                or decode(x, y) != s + "<turn|>\n"
            ):
                record["action"] = "partial match"
            else:
                record.update(coord=r["coord"], source=r["source"], stage=r["stage"])
                data.append(p)
        choices.append(record)
    return choices, data


def main():
    choices, data = selection()
    counts = Counter(r["action"] for r in choices)
    print(counts, flush=True)
    if not counts["swap"]:
        raise ValueError("no matches")
    immutable_rows(ROOT / "choices.jsonl", choices)
    immutable(
        ROOT / "selection.json",
        {"counts": counts, "ledger": file_hash(ROOT / "choices.jsonl")},
    )
    export(data, FOLDER)


if __name__ == "__main__":
    main()
