"""Resolve overloaded token fields from descriptions without copying any argument values."""

from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_literal_checks import ROOT, inspect


def exempt(f, prop):
    name = f.split(".")[-1]
    description = prop.get("description", "")
    return (
        name
        in {
            "get_balance",
            "get_token_price",
            "get_token_balance",
            "Get Token Price",
            "Get Token Balance",
        }
        and description.startswith(
            (
                "The token for which",
                "The contract address of the token",
                "The token identifier",
                "The token address",
                "The token contract address",
            )
        )
    ) or (
        name in {"shorts_sound_attribution", "channel", "playlist", "related_videos"}
        and description.startswith("Pagination token ")
    )


def main():
    folder = ROOT / "delivery-screened-01"
    report = folder / "literal-02.json"
    proof = load(report)
    path = report.with_suffix(".jsonl")
    if file_hash(path) != proof["findings"] or any(
        file_hash(Path(f)) != h for f, h in proof["pins"].items()
    ):
        raise ValueError("input drift")
    pending = {r["id"]: r for r in rows(path)}
    if len(pending) != proof["targets"]:
        raise ValueError("target coverage")
    decisions = []
    counts = Counter()
    for r in rows(ROOT / "selected.jsonl"):
        if r[4] not in pending:
            continue
        p = pending.pop(r[4])
        if p["issues"] != list(inspect(r[8], r[9], True)) or r[:3] != p["source"]:
            raise ValueError("replay")
        specs = {t["function"]["name"]: t["function"] for t in r[9]}
        flags = set()
        for i, j, kind, key in p["issues"]:
            if key == "token":
                name = r[8][i]["tool_calls"][j]["function"]["name"]
                if exempt(name, specs[name]["parameters"]["properties"][key]):
                    continue
            flags.add(kind)
        decisions.append({"id": r[4], "flags": sorted(flags)})
        counts.update(flags or {"exempt"})
    if pending:
        raise ValueError("missing")
    dest = folder / "literal-review-02.jsonl"
    immutable_rows(dest, decisions)
    immutable(
        dest.with_suffix(".json"),
        {
            "training_ready": False,
            "counts": counts,
            "report": file_hash(report),
            "decisions": file_hash(dest),
        },
    )
    print(counts)


if __name__ == "__main__":
    main()
