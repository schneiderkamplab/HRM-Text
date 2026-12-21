"""Blind inspection draw and offline replay of source, writing and review requests."""

import argparse
import asyncio
from collections import Counter, defaultdict

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import story_workbench as work
from scripts.dfm16_v12.story_crosscheck import verify
from scripts.dfm16_v12.story_gate import collision_index, repeated_requests
from scripts.dfm16_v12.story_names import audit
from scripts.dfm16_v12.story_reuse import audit as reuse
from scripts.dfm16_v12.story_workbench import NAME, ROOT


def draw(packets, limit=5):
    groups = defaultdict(list)
    by_hash = {}
    for p in packets:
        visible = {k: p[k] for k in ("language", "task", "messages")}
        key = digest(visible)
        if key in by_hash:
            raise ValueError("duplicate visible dialogue")
        by_hash[key] = visible
        groups[p["language"], p["task"], p["writer"]].append(key)
    chosen = sorted(k for group in groups.values() for k in sorted(group)[:limit])
    return [{"hash": k, **by_hash[k]} for k in chosen]


def main(blind_only):
    packets = list(rows(ROOT / f"{NAME}-packets.jsonl"))
    blind = draw(packets)
    immutable_rows(ROOT / f"{NAME}-blind.jsonl", blind)
    print("parsed", len(packets), "blind", len(blind))
    if blind_only:
        return
    pins = {}
    votes = {}

    async def replay(name, m, prompt, items, generate):
        result = verify(items, m, prompt, name, pins, generate)
        if not generate and not name.startswith(NAME + "-source-"):
            votes[name] = result
        return result

    asyncio.run(work.main(replay))
    parent_path = ROOT / "bilingual-screen-15-packets.jsonl"
    parent = list(rows(parent_path))
    combined = parent + packets
    reuse_stats = reuse(combined)
    names = audit(combined, parent)
    collisions = collision_index(combined)
    repeated = repeated_requests(combined)
    flags = defaultdict(set)
    # Preserve the original first-pass packets and screen dictated replacements
    # independently, including embedded phrases inside longer requests.
    edits = {
        r["id"]: r["decision"]
        for r in rows(ROOT / f"{NAME}-edits-{work.MODELS[1]}.jsonl")
    }
    for p in packets:
        if p["changes"]:
            ms = p["messages"]
            try:
                work.assemble(p, ms[0]["content"], ms[1]["content"], edits[p["id"]])
            except ValueError:
                flags[p["id"]].add("dictated")
    for k in collisions:
        flags[k].add("collision")
    for group in repeated:
        for k in group["ids"]:
            flags[k].add("opening")
    for group in names["recurring"].values():
        for k in group:
            flags[k].add("cast")
    for group in reuse_stats["shared_phrases"].values():
        for k in group:
            flags[k].add("passage")
    for tag in ("repeated_requests", "cross_answers"):
        for group in reuse_stats[tag]:
            for k, _ in group:
                flags[k].add(tag)
    counts = Counter()
    decisions = []
    for p in packets:
        k = p["id"]
        group = p["language"] + "/" + p["task"]
        ballot = {name: v[k] for name, v in votes.items()}
        if len(ballot) != 4:
            raise ValueError("reviews")
        clear = all(v == "accept" for v in ballot.values())
        counts[group + "/parsed"] += 1
        counts[group + "/votes"] += int(clear)
        counts[group + "/screen"] += int(clear and not flags[k])
        decisions.append(
            {
                "id": k,
                "hash": digest(
                    {key: p[key] for key in ("language", "task", "messages")}
                ),
                "flags": sorted(flags[k]),
                "votes": ballot,
                "writer": p["writer"],
            }
        )
    immutable_rows(ROOT / f"{NAME}-decisions.jsonl", decisions)
    pins[parent_path.name] = file_hash(parent_path)
    for suffix in ("decisions", "briefs", "blind", "packets", "held"):
        path = ROOT / f"{NAME}-{suffix}.jsonl"
        pins[path.name] = file_hash(path)
    immutable(
        ROOT / f"{NAME}-replay.json",
        {
            "training_ready": False,
            "pins": pins,
            "counts": counts,
            "reuse": reuse_stats,
            "cast": names,
            "collisions": collisions,
            "openings": repeated,
        },
    )
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind-only", action="store_true")
    main(parser.parse_args().blind_only)
