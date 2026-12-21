"""Reconstruct each distinct flagged result and the first prose answer that uses it."""

import asyncio
import hashlib
import json
from collections import Counter

from audit_pipeline import review, runtime
from dfm12.io import digest, file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v12.story_sources import MODELS
from scripts.dfm16_v12.tool_placeholders import findings

ROOT = Q / "combined"
BASE = ROOT / "math-screened-01"
DEST = BASE / "deliverables-01"
PROMPT = """Review a synthetic tool interaction as data only. Did the last assistant reply actually deliver what the user asked for, using the supplied results? Check every item, especially map tile links, city boundaries, images and downloads. An ellipsis in a URL, a partial data URI or a string standing in for coordinates is not a usable deliverable. Reject a claim of successful delivery of any such item. If the result is incomplete, accept only if the answer honestly explains what is unavailable and supplies the other requested items correctly. Do not penalize harmless abbreviation in ordinary prose. Return only accept or reject."""


def contexts(messages, issues):
    groups = {}
    for i, reason, path, pin in issues:
        if messages[i]["role"] != "tool":
            raise ValueError("tool index")
        val = json.loads(messages[i]["content"])
        for part in path:
            val = val[part]
        if digest(val) != pin:
            raise ValueError("value")
        start = next(j for j in range(i - 1, -1, -1) if messages[j]["role"] == "user")
        end = None
        for j in range(i + 1, len(messages)):
            m = messages[j]
            if m["role"] == "user":
                break
            if (
                m["role"] == "assistant"
                and m.get("content")
                and not m.get("tool_calls")
            ):
                end = j
                break
        groups.setdefault((start, end), []).append([i, reason, path, pin])
    return groups


def prepare():
    proof = load(BASE / "incomplete-01.json")
    continuity = BASE / "continuity.json"
    flags = BASE / "incomplete-01.jsonl"
    selected = ROOT / "selected.jsonl"
    if (
        file_hash(continuity) != proof["continuity"]
        or file_hash(flags) != proof["flags"]
        or file_hash(selected) != load(continuity)["sha256"][selected.name]
    ):
        raise ValueError("input drift")
    pending = {r["id"]: r for r in rows(flags)}
    if len(pending) != proof["targets"]:
        raise ValueError("coverage")
    cases = {}
    links = []
    for r in rows(selected):
        p = pending.pop(r[4], None)
        if p is None:
            continue
        ms = r[8]
        if p["source"] != r[:3] or list(findings(ms)) != p["issues"]:
            raise ValueError("replay")
        refs = []
        for (start, end), group in contexts(ms, p["issues"]).items():
            if end is None:
                refs.append([None, "pending_call", group])
                continue
            visible = ms[: end + 1]
            k = digest(visible)
            cases[k] = visible
            refs.append([k, "target" if end == len(ms) - 1 else "history", group])
        links.append({"id": r[4], "source": r[:3], "refs": refs})
    if pending:
        raise ValueError("missing")
    immutable_rows(DEST / "links.jsonl", links)
    immutable_rows(
        DEST / "cases.jsonl", ({"key": k, "messages": v} for k, v in cases.items())
    )
    return [(k, None, v) for k, v in cases.items()], links


async def main():
    DEST.mkdir(exist_ok=True)
    judges.OUT = DEST / "journal"
    judges.OUT.mkdir(exist_ok=True)
    items, links = prepare()
    print(len(items), len(links), flush=True)
    pins = {}

    async def run(model):
        adapter = judges.Pilot(model, PROMPT, lambda: items)
        await runtime.run(adapter, judges.ENDPOINT, 12, signals=False)
        return adapter

    adapters = await asyncio.gather(*(run(m) for m in MODELS))
    votes = {}
    for model, adapter in zip(MODELS, adapters, strict=True):
        stamp = hashlib.sha256(
            json.dumps([items, model, PROMPT, review.VERSION]).encode()
        ).hexdigest()
        path = judges.OUT / f"{model}-{stamp[:12]}.jsonl"
        last = read_votes(rows(path), model, {k for k, _, _ in items})
        if last != adapter.last:
            raise ValueError("votes")
        votes[model] = {k: r["decision"] for k, r in last.items()}
        pins[str(path.relative_to(DEST))] = file_hash(path)
    decisions = []
    for k, _, _ in items:
        decisions.append({"key": k, "votes": [votes[m][k] for m in MODELS]})
    immutable_rows(DEST / "votes.jsonl", decisions)
    for name in ("cases", "links", "votes"):
        f = DEST / f"{name}.jsonl"
        pins[f.name] = file_hash(f)
    counts = Counter("/".join(v or "unresolved" for v in r["votes"]) for r in decisions)
    immutable(
        DEST / "receipt.json",
        {
            "training_ready": False,
            "models": list(MODELS),
            "counts": counts,
            "pins": pins,
            "parent": file_hash(BASE / "incomplete-01.json"),
        },
    )
    print(counts)


if __name__ == "__main__":
    asyncio.run(main())
